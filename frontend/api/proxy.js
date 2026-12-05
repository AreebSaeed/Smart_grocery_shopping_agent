const methodsByPath = new Map([
  ["/api/health", ["GET", "HEAD"]],
  ["/api/catalog", ["GET", "HEAD"]],
  ["/api/recipes", ["GET", "HEAD"]],
  ["/api/norms", ["GET", "HEAD"]],
  ["/api/rag/search", ["GET", "HEAD"]],
  ["/api/plan", ["POST"]],
]);

export default {
  async fetch(request) {
    // Vercel selects this function with a rewrite and preserves the original public URL.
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
  },
};
