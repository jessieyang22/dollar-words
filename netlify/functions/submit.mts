import type { Config } from "@netlify/functions";
import { getStore } from "@netlify/blobs";
import { WORDS } from "./words.mjs";

// One blob per player (keyed by a random device id): their name and validated word list.
export default async (req: Request) => {
  let body: { id?: unknown; name?: unknown; words?: unknown };
  try {
    body = await req.json();
  } catch {
    return Response.json({ error: "bad json" }, { status: 400 });
  }
  const id = typeof body.id === "string" && /^[0-9a-f-]{36}$/.test(body.id) ? body.id : null;
  const name = typeof body.name === "string" ? body.name.trim().slice(0, 20) : "";
  if (!id || !name) return Response.json({ error: "id and name required" }, { status: 400 });
  const raw = Array.isArray(body.words) ? body.words.slice(0, 20000) : [];
  const words = [...new Set(raw.filter((w): w is string => typeof w === "string" && WORDS.has(w)))];
  if (words.length === 0) {
    await getStore("players").delete(id);
    return Response.json({ ok: true, count: 0 });
  }
  await getStore("players").setJSON(id, { name, words, updated: Date.now() });
  return Response.json({ ok: true, count: words.length });
};

export const config: Config = { path: "/api/submit", method: "POST" };
