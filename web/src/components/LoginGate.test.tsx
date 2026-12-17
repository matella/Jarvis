import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, api } from "../lib/api";
import { LoginGate } from "./LoginGate";

describe("LoginGate", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("offers connection settings on the login view when auth returns 401", async () => {
    vi.spyOn(api.facts, "list").mockRejectedValueOnce(new ApiError(401, "401 Unauthorized"));
    const onOpenSettings = vi.fn();

    render(
      <LoginGate onOpenSettings={onOpenSettings}>
        <div>ready</div>
      </LoginGate>,
    );

    const btn = await screen.findByRole("button", { name: /connection settings/i });
    fireEvent.click(btn);
    expect(onOpenSettings).toHaveBeenCalledTimes(1);
  });

  it("offers connection settings on the offline view when gateway is unreachable", async () => {
    vi.spyOn(api.facts, "list").mockRejectedValueOnce(new Error("network down"));
    const onOpenSettings = vi.fn();

    render(
      <LoginGate onOpenSettings={onOpenSettings}>
        <div>ready</div>
      </LoginGate>,
    );

    await waitFor(() => expect(screen.getByText(/gateway unreachable/i)).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: /connection settings/i }));
    expect(onOpenSettings).toHaveBeenCalledTimes(1);
  });
});
