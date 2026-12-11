import type { Config } from "@netlify/functions";
import { getStore } from "@netlify/blobs";

type Player = { name: string; words: string[]; updated: number };

// Reads every player blob and ranks by unique $100 words. Fine at hobby scale.
export default async () => {
  const store = getStore("players");
  const { blobs } = await store.list();
  const players = (
    await Promise.all(blobs.map((b) => store.get(b.key, { type: "json" }) as Promise<Player | null>))
  ).filter((p): p is Player => p !== null && p.words.length > 0);
  const ranked = players
    .map((p) => ({ name: p.name, count: p.words.length, updated: p.updated }))
    .sort((a, b) => b.count - a.count || a.updated - b.updated)
    .slice(0, 25);
  const recent = players
    .sort((a, b) => b.updated - a.updated)
    .slice(0, 10)
    .flatMap((p) => p.words.slice(0, 3).map((w) => ({ w, name: p.name })))
    .slice(0, 24);
  return Response.json(
    { players: ranked, recent },
    { headers: { "cache-control": "public, max-age=15" } },
  );
};

export const config: Config = { path: "/api/leaderboard", method: "GET" };
