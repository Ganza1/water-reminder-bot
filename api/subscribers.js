import { redis } from "./_redis.js";

export default async function handler(request, response) {
  if (request.method !== "GET") return response.status(405).end();
  if (
    !process.env.BOT_SHARED_SECRET ||
    request.headers.authorization !== `Bearer ${process.env.BOT_SHARED_SECRET}`
  ) {
    return response.status(401).json({ ok: false });
  }

  const subscribers = (await redis(["SMEMBERS", "water-reminder:subscribers"])) || [];
  return response.status(200).json({ subscribers });
}
