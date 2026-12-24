import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import StarGateModal from "../components/StarGateModal";

const props = {
  open: true,
  repo: "ar-yan9/resume-tailor",
  baseline: 12,
  onClose: vi.fn(),
  onPassed: vi.fn(),
};

const jsonResponse = (body: unknown, ok = true, status = 200) => ({
  ok,
  status,
  statusText: ok ? "OK" : "Error",
  json: async () => body,
});

describe("StarGateModal", () => {
  it("shows the repo link, the baseline and the honest limit", () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ baseline: 12, repo: "ar-yan9/resume-tailor" })));
    render(<StarGateModal {...props} />);
    expect(screen.getByRole("link", { name: /github.com\/ar-yan9\/resume-tailor/i })).toBeInTheDocument();
    expect(screen.getByText(/stars when this opened: 12/i)).toBeInTheDocument();
    expect(screen.getByText(/cannot tell who starred/i)).toBeInTheDocument();
  });

  it("stays closed while the count has not moved", async () => {
    const user = userEvent.setup();
    const onPassed = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ baseline: 12 }))
      .mockResolvedValueOnce(jsonResponse({ passed: false, baseline: 12, current: 12, note: "" }));
    vi.stubGlobal("fetch", fetchMock);

    render(<StarGateModal {...props} onPassed={onPassed} />);
    await user.click(screen.getByRole("button", { name: /check/i }));
    expect(await screen.findByTestId("gate-not-up")).toHaveTextContent(/has not gone up/i);
    expect(onPassed).not.toHaveBeenCalled();
  });

  it("says still checking when GitHub does not answer, and allows a retry", async () => {
    const user = userEvent.setup();
    const onPassed = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ baseline: 12 }))
      .mockResolvedValueOnce(jsonResponse({ detail: { code: "github_unavailable" } }, false, 503))
      .mockResolvedValueOnce(jsonResponse({ passed: true, baseline: 12, current: 13, note: "" }));
    vi.stubGlobal("fetch", fetchMock);

    render(<StarGateModal {...props} onPassed={onPassed} />);
    await user.click(screen.getByRole("button", { name: /check/i }));
    expect(await screen.findByTestId("gate-still")).toHaveTextContent(/still checking/i);
    expect(onPassed).not.toHaveBeenCalled();

    await user.click(screen.getByRole("button", { name: /check/i }));
    await waitFor(() => expect(onPassed).toHaveBeenCalled());
  });

  it("continues when the count went up", async () => {
    const user = userEvent.setup();
    const onPassed = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ baseline: 12 }))
      .mockResolvedValueOnce(jsonResponse({ passed: true, baseline: 12, current: 13, note: "" }));
    vi.stubGlobal("fetch", fetchMock);

    render(<StarGateModal {...props} onPassed={onPassed} />);
    await user.click(screen.getByRole("button", { name: /check/i }));
    await waitFor(() => expect(onPassed).toHaveBeenCalled());
  });
});
