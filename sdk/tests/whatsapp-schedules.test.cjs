const assert = require("node:assert/strict");
const http = require("node:http");
const { test } = require("node:test");
const WhatsappClient = require("../dist/whatsapp.client.js").default;

test("personal schedules encode filters and preserve server pagination", async () => {
  const client = new WhatsappClient("http://127.0.0.1");
  const controller = new AbortController();
  let request;
  const payload = { data: [], pagination: { current: 2, totalRows: 14, totalPages: 2 } };
  client.ax.get = async (url, config) => {
    request = { url: new URL(url, "http://127.0.0.1"), config };
    return { data: payload };
  };
  const result = await client.getMySchedules({ search: "ação & retorno", page: "2", perPage: "10", period: "custom", scheduledFrom: "2026-11-13T03:00:00Z", scheduledTo: "2026-11-14T03:00:00Z", sortOrder: "desc" }, controller.signal);
  assert.equal(request.url.pathname, "/api/whatsapp/schedules/mine");
  assert.equal(request.url.searchParams.get("search"), "ação & retorno");
  assert.equal(request.url.searchParams.get("scheduledTo"), "2026-11-14T03:00:00Z");
  assert.equal(request.config.signal, controller.signal);
  assert.equal(result, payload);
});

test("administrative unified query keeps the existing route and page size", async () => {
  const client = new WhatsappClient("http://127.0.0.1");
  client.ax.get = async (url) => {
    const parsed = new URL(url, "http://127.0.0.1");
    assert.equal(parsed.pathname, "/api/whatsapp/schedules/unified");
    assert.equal(parsed.searchParams.get("userId"), "7");
    assert.equal(parsed.searchParams.get("perPage"), "100");
    return { data: { data: [] } };
  };
  await client.getUnifiedSchedules({ userId: "7", perPage: "100" });
});

test("personal schedule requests abort the HTTP transport", async () => {
  const server = http.createServer();
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const address = server.address();
  const client = new WhatsappClient(`http://127.0.0.1:${address.port}`);
  const controller = new AbortController();
  const accepted = new Promise((resolve) => server.once("request", resolve));
  try {
    const request = client.getMySchedules({}, controller.signal);
    await accepted;
    controller.abort();
    await assert.rejects(request, (error) => error.cause?.code === "ERR_CANCELED");
  } finally {
    server.closeAllConnections();
    await new Promise((resolve) => server.close(resolve));
  }
});
