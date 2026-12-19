"""Isolated test trading store; no payment, settlement, or live-money functionality."""
from uuid import uuid4

from api.repository import NotFoundError, ValidationError_, calculate_order_amounts, utcnow


def trade_store(repo):
    # The memory repository owns its own store and lock; resetting it resets test data.
    if repo.name == 'memory' and not hasattr(repo, '_trades'):
        with repo._lock:
            if not hasattr(repo, '_trades'):
                repo._trades = {'listings': {}, 'orders': {}, 'disputes': {}}
    return Trading(repo)


class Trading:
    def __init__(self, repo):
        self.repo = repo

    def create_listing(self, seller, data):
        item = {'id': uuid4(), 'seller_id': seller, **data, 'created_at': utcnow()}
        if self.repo.name == 'memory':
            with self.repo._lock:
                self.repo._trades['listings'][item['id']] = item
                return dict(item)
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('insert into trade_listings (id, seller_id, crop, state, quantity_kg, price_ngn) values (%s,%s,%s,%s,%s,%s) returning *',
                        (str(item['id']), str(seller), data['crop'], data['state'], data['quantity_kg'], data['price_ngn']))
            return cur.fetchone()

    def update_listing(self, seller, listing_id, available_quantity, price, expected_quantity, expected_price):
        # Quantity means available stock only; existing orders retain their totals.
        # Locking the same listing row as order/cancellation serializes stock changes.
        if self.repo.name == 'memory':
            with self.repo._lock:
                item = self.repo._trades['listings'].get(listing_id)
                if not item or item['seller_id'] != seller:
                    raise NotFoundError('Listing not found')
                if item['quantity_kg'] != expected_quantity or item['price_ngn'] != expected_price:
                    raise ValidationError_('Listing changed; refresh before editing')
                item['quantity_kg'] = available_quantity
                item['price_ngn'] = price
                return dict(item)
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select * from trade_listings where id=%s and seller_id=%s for update', (str(listing_id), str(seller)))
            item = cur.fetchone()
            if not item:
                raise NotFoundError('Listing not found')
            if item['quantity_kg'] != expected_quantity or item['price_ngn'] != expected_price:
                raise ValidationError_('Listing changed; refresh before editing')
            cur.execute('update trade_listings set quantity_kg=%s, price_ngn=%s where id=%s returning *',
                        (available_quantity, price, str(listing_id)))
            return cur.fetchone()

    def my_listings(self, seller):
        if self.repo.name == 'memory':
            with self.repo._lock:
                return [dict(i) for i in reversed(list(self.repo._trades['listings'].values())) if i['seller_id'] == seller][:100]
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select * from trade_listings where seller_id=%s order by created_at desc, id desc limit 100', (str(seller),))
            return cur.fetchall()

    def browse(self):
        if self.repo.name == 'memory':
            with self.repo._lock:
                return [{k: v for k, v in i.items() if k != 'seller_id'} for i in reversed(list(self.repo._trades['listings'].values())) if i['quantity_kg'] > 0][:100]
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select id, crop, state, quantity_kg, price_ngn, created_at from trade_listings where quantity_kg > 0 order by created_at desc, id desc limit 100')
            return cur.fetchall()

    def place_order(self, buyer, listing_id, quantity, request_id):
        if self.repo.name == 'memory':
            with self.repo._lock:
                store = self.repo._trades
                previous = next((o for o in store['orders'].values() if o['buyer_id'] == buyer and o['request_id'] == request_id), None)
                if previous:
                    return self._retry(previous, listing_id, quantity)
                listing = store['listings'].get(listing_id)
                if not listing:
                    raise NotFoundError('Listing not found')
                if listing['quantity_kg'] < quantity:
                    raise ValidationError_('Insufficient stock')
                gross, _ = calculate_order_amounts(quantity, listing['price_ngn'])
                listing['quantity_kg'] -= quantity
                order = {'id': uuid4(), 'request_id': request_id, 'listing_id': listing_id, 'buyer_id': buyer,
                         'seller_id': listing['seller_id'], 'quantity_kg': quantity, 'total_ngn': gross,
                         'status': 'pending', 'created_at': utcnow()}
                store['orders'][order['id']] = order
                return dict(order)
        with self.repo._conn() as conn, conn.cursor() as cur:
            # Serialize all operations per buyer so concurrent retries cannot duplicate orders.
            cur.execute('select user_id from account_profiles where user_id=%s for update', (str(buyer),))
            cur.execute('select * from trade_orders where buyer_id=%s and request_id=%s', (str(buyer), str(request_id)))
            previous = cur.fetchone()
            if previous:
                return self._retry(previous, listing_id, quantity)
            cur.execute('select * from trade_listings where id=%s for update', (str(listing_id),))
            listing = cur.fetchone()
            if not listing:
                raise NotFoundError('Listing not found')
            if listing['quantity_kg'] < quantity:
                raise ValidationError_('Insufficient stock')
            gross, _ = calculate_order_amounts(quantity, listing['price_ngn'])
            cur.execute('update trade_listings set quantity_kg=quantity_kg-%s where id=%s', (quantity, str(listing_id)))
            cur.execute("insert into trade_orders (id,request_id,listing_id,buyer_id,seller_id,quantity_kg,total_ngn,status) values (%s,%s,%s,%s,%s,%s,%s,'pending') returning *",
                        (str(uuid4()), str(request_id), str(listing_id), str(buyer), listing['seller_id'], quantity, gross))
            return cur.fetchone()

    @staticmethod
    def _retry(previous, listing_id, quantity):
        if previous['listing_id'] != listing_id or previous['quantity_kg'] != quantity:
            raise ValidationError_('Request ID was already used for another order')
        return dict(previous)

    def my_orders(self, user):
        if self.repo.name == 'memory':
            with self.repo._lock:
                return [dict(o) for o in reversed(list(self.repo._trades['orders'].values())) if user in (o['buyer_id'], o['seller_id'])][:100]
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select * from trade_orders where buyer_id=%s or seller_id=%s order by created_at desc, id desc limit 100', (str(user), str(user)))
            return cur.fetchall()

    def cancel(self, buyer, order_id):
        if self.repo.name == 'memory':
            with self.repo._lock:
                o = self.repo._trades['orders'].get(order_id)
                if not o or o['buyer_id'] != buyer:
                    raise NotFoundError('Order not found')
                if o['status'] == 'pending':
                    if order_id in self.repo._trades['disputes']:
                        raise ValidationError_('A disputed order cannot be cancelled')
                    o['status'] = 'cancelled'
                    self.repo._trades['listings'][o['listing_id']]['quantity_kg'] += o['quantity_kg']
                return dict(o)
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select * from trade_orders where id=%s and buyer_id=%s for update', (str(order_id), str(buyer)))
            order = cur.fetchone()
            if not order:
                raise NotFoundError('Order not found')
            if order['status'] == 'pending':
                cur.execute('select 1 from trade_disputes where order_id=%s', (str(order_id),))
                if cur.fetchone():
                    raise ValidationError_('A disputed order cannot be cancelled')
                cur.execute('update trade_listings set quantity_kg=quantity_kg+%s where id=%s', (order['quantity_kg'], order['listing_id']))
                cur.execute("update trade_orders set status='cancelled' where id=%s returning *", (str(order_id),))
                order = cur.fetchone()
            return order

    def get_dispute(self, user, order_id):
        if self.repo.name == 'memory':
            with self.repo._lock:
                order = self.repo._trades['orders'].get(order_id)
                dispute = self.repo._trades['disputes'].get(order_id)
                if not order or user not in (order['buyer_id'], order['seller_id']) or not dispute:
                    raise NotFoundError('Dispute not found')
                return dict(dispute)
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select d.* from trade_disputes d join trade_orders o on o.id=d.order_id where d.order_id=%s and (o.buyer_id=%s or o.seller_id=%s)', (str(order_id), str(user), str(user)))
            dispute = cur.fetchone()
            if not dispute:
                raise NotFoundError('Dispute not found')
            return dispute

    def dispute(self, user, order_id, reason):
        if self.repo.name == 'memory':
            with self.repo._lock:
                store = self.repo._trades
                o = store['orders'].get(order_id)
                if not o or user not in (o['buyer_id'], o['seller_id']):
                    raise NotFoundError('Order not found')
                if o['status'] != 'pending' or order_id in store['disputes']:
                    raise ValidationError_('Order is cancelled or already disputed')
                item = {'id': uuid4(), 'order_id': order_id, 'opened_by': user, 'reason': reason, 'created_at': utcnow()}
                store['disputes'][order_id] = item
                return dict(item)
        with self.repo._conn() as conn, conn.cursor() as cur:
            cur.execute('select * from trade_orders where id=%s and (buyer_id=%s or seller_id=%s) for update', (str(order_id), str(user), str(user)))
            order = cur.fetchone()
            if not order:
                raise NotFoundError('Order not found')
            cur.execute('select 1 from trade_disputes where order_id=%s', (str(order_id),))
            if order['status'] != 'pending' or cur.fetchone():
                raise ValidationError_('Order is cancelled or already disputed')
            cur.execute('insert into trade_disputes (id,order_id,opened_by,reason) values (%s,%s,%s,%s) returning *', (str(uuid4()), str(order_id), str(user), reason))
            return cur.fetchone()
