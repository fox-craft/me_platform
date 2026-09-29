import { NextResponse } from "next/server";
import { backendClient } from "@/lib/backend/backend-client";

/**
 * Step 1 of the unique-ID + OTP flow.
 * The UI posts the participant's phone/national ID here; we forward it to
 * the Spring Boot "get token" endpoint, which validates the ID, looks up the
 * user, and dispatches an OTP over SMS. We hand back only a challengeId and
 * a masked contact so the OTP itself never reaches the browser.
 *
 * (In mock mode the response also includes `devOtp` purely so this demo is
 * usable without a real SMS gateway — remove once USE_MOCKS is false.)
 */
export async function POST(request: Request) {
  const body = await request.json().catch(() => null);
  const uniqueId = body?.uniqueId as string | undefined;

  if (!uniqueId) {
    return NextResponse.json({ message: "uniqueId is required" }, { status: 400 });
  }

  const result = await backendClient.requestOtp(uniqueId);
  if (!result) {
    return NextResponse.json({ message: "We couldn't find an account with that ID" }, { status: 404 });
  }

  return NextResponse.json(result);
}
