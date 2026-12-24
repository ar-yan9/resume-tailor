import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import Admin from "../pages/Admin";

describe("Admin", () => {
  it("shows nothing to an account that is not the owner", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        statusText: "Not Found",
        json: async () => ({ detail: "Not found" }),
      }),
    );
    render(<Admin />);
    expect(await screen.findByText("Not found")).toBeInTheDocument();
  });

  it("shows hashed IPs to the owner", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          users: [
            {
              id: 1,
              email: "owner@example.com",
              name: "Owner",
              created_at: new Date().toISOString(),
              last_login_at: new Date().toISOString(),
              login_count: 3,
              last_ip_hash: "a1b2c3d4e5f6a7b8c9d0e1f2",
              applications: 1,
              versions: 2,
            },
          ],
          totals: { users: 1, active_today: 1, versions: 2 },
          recent: [
            { user_id: 1, ip_hash: "a1b2c3d4e5f6a7b8c9d0e1f2", action: "login", at: new Date().toISOString() },
          ],
        }),
      }),
    );
    render(<Admin />);
    expect(await screen.findByText("owner@example.com")).toBeInTheDocument();
    expect(screen.getAllByText("a1b2c3d4e5f6a7b8c9d0e1f2").length).toBeGreaterThan(0);
  });
});
