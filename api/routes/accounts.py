"""Feature-gated Supabase Auth foundation; not yet a marketplace authorization system."""
import os
from typing import Literal
from urllib.parse import urlparse
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from api.repository import get_repository

router = APIRouter()


def settings() -> tuple[str, str]:
    if os.getenv('ENABLE_ACCOUNTS', '').lower() != 'true':
        raise HTTPException(status_code=404, detail='Accounts are not enabled')
    url = os.getenv('SUPABASE_URL', '').rstrip('/')
    key = os.getenv('SUPABASE_PUBLISHABLE_KEY', '')
    parsed = urlparse(url)
    if (parsed.scheme != 'https' or not parsed.hostname or
            not parsed.hostname.endswith('.supabase.co') or parsed.path or
            parsed.query or parsed.fragment or parsed.username or parsed.password or not key):
        raise HTTPException(status_code=503, detail='Account service is not configured')
    return url, key


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class RecoveryRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class PasswordUpdate(BaseModel):
    password: str = Field(min_length=8, max_length=128)


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal['bearer'] = 'bearer'
    expires_in: int


class AccountRole(BaseModel):
    role: Literal['buyer', 'seller']


class Profile(AccountRole):
    user_id: UUID


def provider_request(method: str, path: str, *, token: str | None = None, body: dict | None = None) -> httpx.Response:
    url, key = settings()
    headers = {'apikey': key}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        return httpx.request(method, url + '/auth/v1/' + path, headers=headers, json=body,
                             timeout=10, follow_redirects=False)
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail='Account service unavailable') from exc


@router.post('/signup', status_code=202)
def signup(payload: Credentials):
    response = provider_request('POST', 'signup', body=payload.model_dump())
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    if response.status_code >= 400:
        raise HTTPException(status_code=400, detail='Unable to register; check your details and try again')
    # Never return a session from signup: email confirmation must be enabled at the provider.
    return {'message': 'If registration is accepted, check your email for a confirmation link.'}


@router.post('/login', response_model=LoginResponse)
def login(payload: Credentials):
    response = provider_request('POST', 'token?grant_type=password', body=payload.model_dump())
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail='Invalid credentials or unconfirmed email')
    try:
        data = response.json()
        token, expires = data['access_token'], int(data['expires_in'])
        if not isinstance(token, str) or not token or expires <= 0:
            raise ValueError('invalid response')
    except (KeyError, ValueError, TypeError):
        raise HTTPException(status_code=503, detail='Invalid response from account service') from None
    return LoginResponse(access_token=token, expires_in=expires)


@router.post('/recover', status_code=202)
def request_recovery(payload: RecoveryRequest):
    response = provider_request('POST', 'recover', body=payload.model_dump())
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    # Do not disclose whether the address exists or was accepted by the provider.
    return {'message': 'If the address is eligible, a recovery email will be sent.'}


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith('Bearer ') or not authorization[7:].strip():
        raise HTTPException(status_code=401, detail='Sign in required')
    return authorization[7:].strip()


def current_user(authorization: str | None = Header(default=None)) -> UUID:
    settings()
    token = bearer_token(authorization)
    response = provider_request('GET', 'user', token=token)
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail='Invalid or expired session')
    try:
        user = response.json()
        if not isinstance(user, dict) or not user.get('email_confirmed_at'):
            raise ValueError('Email unconfirmed')
        return UUID(user['id'])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail='Invalid or unconfirmed account') from None


@router.post('/profile', response_model=Profile)
def create_profile(payload: AccountRole, user_id: UUID = Depends(current_user)):
    profile = get_repository().create_account_profile(user_id, payload.role)
    if profile['role'] != payload.role:
        raise HTTPException(status_code=409, detail='Account role is already set')
    return profile


@router.get('/profile', response_model=Profile)
def get_profile(user_id: UUID = Depends(current_user)):
    profile = get_repository().get_account_profile(user_id)
    if profile is None:
        raise HTTPException(status_code=404, detail='Choose an account role first')
    return profile


@router.put('/password', status_code=204)
def update_password(payload: PasswordUpdate, authorization: str | None = Header(default=None),
                    user_id: UUID = Depends(current_user)):
    # The provider validates the bearer token again on the mutation.
    response = provider_request('PUT', 'user', token=bearer_token(authorization), body=payload.model_dump())
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    if response.status_code in (401, 403):
        raise HTTPException(status_code=401, detail='Invalid or expired recovery link')
    if not 200 <= response.status_code < 300:
        raise HTTPException(status_code=400, detail='Password could not be updated; request a new link or try another password')


@router.post('/logout', status_code=204)
def logout(authorization: str | None = Header(default=None)):
    settings()
    response = provider_request('POST', 'logout?scope=local', token=bearer_token(authorization))
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(status_code=503, detail='Account service unavailable or rate limited')
    if not 200 <= response.status_code < 300:
        raise HTTPException(status_code=401, detail='Invalid or expired session')
