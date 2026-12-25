"use client";

import { apiGet, apiPost, ApiErrorClass } from "./client";

export interface RegisterRequest {
  email: string;
  password: string;
  full_name: string;
}

export interface RegisterResponse {
  id: string;
  email: string;
  full_name: string;
  user: {
    id: string;
    email: string;
    full_name: string;
    locale: string;
    timezone: string;
  };
  message: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface MeResponse {
  user: {
    id: string;
    email: string;
    full_name: string;
    locale: string;
    timezone: string;
  };
}

export interface OAuthStartResponse {
  authorization_url: string;
  state: string;
}

export async function register(input: RegisterRequest): Promise<RegisterResponse> {
  return apiPost<RegisterResponse>("/api/v1/auth/register", input);
}

export async function login(input: LoginRequest): Promise<void> {
  await apiPost("/api/v1/auth/login", input);
}

export async function verifyEmail(token: string): Promise<void> {
  await apiPost(`/api/v1/auth/verify-email?token=${encodeURIComponent(token)}`, undefined);
}

export async function forgotPassword(email: string): Promise<void> {
  await apiPost("/api/v1/auth/forgot-password", { email });
}

export async function resetPassword(token: string, newPassword: string): Promise<void> {
  await apiPost("/api/v1/auth/reset-password", { token, new_password: newPassword });
}

export async function me(): Promise<MeResponse> {
  return apiGet<MeResponse>("/api/v1/me");
}

export async function logout(): Promise<void> {
  await apiPost("/api/v1/auth/logout", undefined);
}

export async function oauthStart(provider: string): Promise<OAuthStartResponse> {
  return apiGet<OAuthStartResponse>(`/api/v1/auth/oauth/${encodeURIComponent(provider)}/start`);
}

export { ApiErrorClass };
