import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import Login from "../pages/Login";

describe("Login", () => {
  it("refuses to submit without an email and password", async () => {
    const user = userEvent.setup();
    const onSignedIn = vi.fn();
    render(<Login onSignedIn={onSignedIn} />);
    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/email and password/i);
    expect(onSignedIn).not.toHaveBeenCalled();
  });

  it("signs in and passes the user back", async () => {
    const user = userEvent.setup();
    const onSignedIn = vi.fn();
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ id: 1, email: "a@example.com", name: "A", role: "user" }),
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<Login onSignedIn={onSignedIn} />);
    await user.type(screen.getByLabelText(/email/i), "a@example.com");
    await user.type(screen.getByLabelText(/password/i), "long-enough-1");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(onSignedIn).toHaveBeenCalled());
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({ method: "POST", credentials: "include" }),
    );
  });

  it("shows the server message on a wrong password", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        statusText: "Unauthorized",
        json: async () => ({ detail: "Wrong email or password" }),
      }),
    );
    render(<Login onSignedIn={vi.fn()} />);
    await user.type(screen.getByLabelText(/email/i), "a@example.com");
    await user.type(screen.getByLabelText(/password/i), "nope");
    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Wrong email or password");
  });
});
