import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, beforeEach } from "vitest";

import { AuthProvider, useAuth } from "@/lib/auth";

const STORAGE_KEY = "enterprise-assistant.token";

function Consumer() {
  const { token, clearToken } = useAuth();
  return (
    <div>
      <span>token: {token}</span>
      <button onClick={clearToken}>Disconnect</button>
    </div>
  );
}

beforeEach(() => {
  window.localStorage.clear();
});

describe("AuthProvider", () => {
  it("shows the connect form when no token is stored", async () => {
    render(
      <AuthProvider>
        <Consumer />
      </AuthProvider>,
    );

    expect(await screen.findByText("Enterprise Assistant")).toBeInTheDocument();
    expect(screen.queryByText(/token:/)).not.toBeInTheDocument();
  });

  it("connects with a token entered in the form and persists it", async () => {
    const user = userEvent.setup();
    render(
      <AuthProvider>
        <Consumer />
      </AuthProvider>,
    );

    await user.type(await screen.findByPlaceholderText("tok_alice"), "tok_bob");
    await user.click(screen.getByRole("button", { name: "Connect" }));

    expect(await screen.findByText("token: tok_bob")).toBeInTheDocument();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe("tok_bob");
  });

  it("renders children directly when a token is already stored", async () => {
    window.localStorage.setItem(STORAGE_KEY, "tok_existing");
    render(
      <AuthProvider>
        <Consumer />
      </AuthProvider>,
    );

    expect(await screen.findByText("token: tok_existing")).toBeInTheDocument();
  });

  it("clears the token and localStorage on disconnect", async () => {
    const user = userEvent.setup();
    window.localStorage.setItem(STORAGE_KEY, "tok_existing");
    render(
      <AuthProvider>
        <Consumer />
      </AuthProvider>,
    );

    await user.click(await screen.findByRole("button", { name: "Disconnect" }));

    expect(await screen.findByText("Enterprise Assistant")).toBeInTheDocument();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });
});
