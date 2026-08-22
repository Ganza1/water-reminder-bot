import { redis } from "./_redis.js";

export default async function handler(request, response) {
  if (request.method !== "POST") return response.status(405).end();
  if (
    !process.env.BOT_SHARED_SECRET ||
    request.headers["x-telegram-bot-api-secret-token"] !== process.env.BOT_SHARED_SECRET
  ) {
    return response.status(401).json({ ok: false });
  }

  const message = request.body?.message;
  const chatId = message?.chat?.id;
  const command = message?.text?.trim().split(/\s+/)[0].split("@")[0];
  if (!chatId || !command) return response.status(200).json({ ok: true });

  if (command === "/start") {
    await redis(["SADD", "water-reminder:subscribers", String(chatId)]);
    return response.status(200).json({
      method: "sendMessage",
      chat_id: chatId,
      text: "💧 Готово! Буду напоминать пить воду каждый час с 08:00 до 22:00 по Москве.\n\n/stop — отключить.",
    });
  }

  if (command === "/stop") {
    await redis(["SREM", "water-reminder:subscribers", String(chatId)]);
    return response.status(200).json({
      method: "sendMessage",
      chat_id: chatId,
      text: "Напоминания отключены. Вернуть их можно командой /start.",
    });
  }

  return response.status(200).json({ ok: true });
}
