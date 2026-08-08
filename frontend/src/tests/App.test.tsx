import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";

import App from "../App";

function renderApp(initialRoute = "/") {
  const queryClient = new QueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialRoute]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("App routing", () => {
  it("renders the landing page on the root route", () => {
    renderApp("/");
    expect(screen.getByText(/into professional project specifications/i)).toBeInTheDocument();
  });

  it("renders the sign-in page on /signin", () => {
    renderApp("/signin");
    expect(screen.getByText(/welcome back/i)).toBeInTheDocument();
  });
});
