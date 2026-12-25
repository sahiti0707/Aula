"use client";

import { apiGet, apiPost } from "./client";

export interface OnboardingStartResponse {
  workspace_id: string;
  workspace_name: string;
  workspace_slug: string;
  completed_steps: string[];
  next_step: string | null;
  percent_complete: number;
}

export interface OnboardingStatusResponse {
  workspace_id: string;
  completed_steps: string[];
  next_step: string | null;
  percent_complete: number;
}

export interface OnboardingCompleteStepRequest {
  step: string;
}

export interface OnboardingCompleteStepResponse {
  workspace_id: string;
  completed_steps: string[];
  next_step: string | null;
  percent_complete: number;
  updated_at: string;
}

export async function startOnboarding(): Promise<OnboardingStartResponse> {
  return apiPost<OnboardingStartResponse>("/api/v1/onboarding/start", undefined);
}

export async function getOnboardingStatus(): Promise<OnboardingStatusResponse> {
  return apiGet<OnboardingStatusResponse>("/api/v1/onboarding/status");
}

export async function completeOnboardingStep(step: string): Promise<OnboardingCompleteStepResponse> {
  return apiPost<OnboardingCompleteStepResponse>("/api/v1/onboarding/complete-step", { step });
}
