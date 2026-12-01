/**
 * Send website forms to the Django backend (browser side).
 * Endpoints: POST {Base_Url}/api/forms/enquiries/ and /api/forms/dealer-applications/
 */

import { Base_Url } from "@/components/BaseUrl";

export type FormEndpoint = "enquiries" | "dealer-applications";

/** Name of the hidden anti-spam field; real visitors never fill it in. */
export const HONEYPOT_FIELD = "website_url";

export async function submitForm(endpoint: FormEndpoint, data: Record<string, unknown>): Promise<boolean> {
  try {
    const res = await fetch(`${Base_Url}/api/forms/${endpoint}/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...data, page_url: window.location.href.slice(0, 500) }),
      signal: AbortSignal.timeout(15000),
    });
    if (!res.ok) console.warn(`[forms] ${endpoint} answered ${res.status}:`, await res.text().catch(() => ""));
    return res.ok;
  } catch (error) {
    console.warn(`[forms] ${endpoint} could not be sent:`, (error as Error).message);
    return false;
  }
}
