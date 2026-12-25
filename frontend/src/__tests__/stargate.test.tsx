import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import StarPromptCard, { starPromptDismissed } from "../components/StarPromptCard";

describe("StarPromptCard", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("asks once, points at the repo, and says it is optional", () => {
    render(<StarPromptCard repo="ar-yan9/resume-tailor" onDismiss={vi.fn()} />);
    expect(screen.getByRole("link", { name: /star on github/i })).toHaveAttribute(
      "href",
      "https://github.com/ar-yan9/resume-tailor",
    );
    expect(screen.getByTestId("star-prompt")).toHaveTextContent(/optional/i);
    expect(screen.getByTestId("star-prompt")).toHaveTextContent(/nothing here is locked behind it/i);
  });

  it("stays dismissed after the user dismisses it", async () => {
    const user = userEvent.setup();
    const onDismiss = vi.fn();
    render(<StarPromptCard repo="ar-yan9/resume-tailor" onDismiss={onDismiss} />);
    expect(starPromptDismissed()).toBe(false);
    await user.click(screen.getByRole("button", { name: "Dismiss" }));
    expect(onDismiss).toHaveBeenCalled();
    expect(starPromptDismissed()).toBe(true);
    expect(screen.queryByTestId("star-prompt")).not.toBeInTheDocument();
  });
});
