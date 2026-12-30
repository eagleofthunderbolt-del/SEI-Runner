// Retirement response for the superseded SEI OAuth/MCP Workers.
// The active agent-facing transport is the private GitHub inbox in SEI issue #24.
export default {
  async fetch() {
    return new Response(
      "This legacy SEI MCP service has been retired. Use the private GitHub inbox described in the SEI repository documentation.",
      {
        status: 410,
        headers: {
          "content-type": "text/plain; charset=utf-8",
          "cache-control": "no-store"
        }
      }
    );
  }
};
