import { Hono } from "hono";
import { readFile } from "node:fs/promises";
import { extname } from "node:path";

const methodsByPath = new Map([
  ["/api/health", ["GET", "HEAD"]],
  ["/api/catalog", ["GET", "HEAD"]],
  ["/api/recipes", ["GET", "HEAD"]],
  ["/api/norms", ["GET", "HEAD"]],
  ["/api/rag/search", ["GET", "HEAD"]],
  ["/api/plan", ["POST"]],
]);

const frontend = new Hono();

const contentTypes = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
};

frontend.all("/api/*", async ({ req: { raw: request } }) => {
  const { pathname, search } = new URL(request.url);
  const allowedMethods = methodsByPath.get(pathname);
  if (!allowedMethods) {
    return Response.json({ error: "API route not found" }, { status: 404 });
  }
  if (!allowedMethods.includes(request.method)) {
    return Response.json({ error: "Method not allowed" }, {
      status: 405,
      headers: { Allow: allowedMethods.join(", ") },
    });
  }

  const backendUrl = process.env.STOCKUP_APP_URL;
  if (!backendUrl) {
    return Response.json({ error: "Planning API is unavailable" }, { status: 503 });
  }

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) headers.set("content-type", contentType);

  try {
    const target = new URL(backendUrl);
    target.pathname = target.pathname.replace(/\/$/, "") + pathname;
    target.search = search;
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "POST" ? await request.arrayBuffer() : undefined,
      redirect: "error",
      signal: request.signal,
    });
    const responseHeaders = new Headers();
    const upstreamType = upstream.headers.get("content-type");
    if (upstreamType) responseHeaders.set("content-type", upstreamType);
    return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return Response.json({ error: "Planning API did not respond" }, { status: 502 });
  }
});

async function serveBuildFile(filename, immutable = false) {
  try {
    const content = await readFile(new URL(`./dist/${filename}`, import.meta.url));
    return new Response(content, {
      headers: {
        "content-type": contentTypes[extname(filename)],
        "cache-control": immutable ? "public, max-age=31536000, immutable" : "no-cache",
      },
    });
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    return new Response("File not found", { status: 404 });
  }
}

frontend.get("/", () => serveBuildFile("index.html"));
frontend.get("/index.html", () => serveBuildFile("index.html"));
for (const filename of ["favicon.svg", "icons.svg", "stockup_logo.png"]) {
  frontend.get(`/${filename}`, () => serveBuildFile(filename));
}
frontend.get("/assets/:filename", (context) => {
  const filename = context.req.param("filename");
  if (!/^[\w-]+\.(js|css|png|svg)$/.test(filename)) return context.notFound();
  return serveBuildFile(`assets/${filename}`, true);
});

export default frontend;
