import "@testing-library/jest-dom";

// jsdom doesn't implement IntersectionObserver -- several pages (e.g. Home's
// scroll-reveal animations) use it, so tests need a no-op stand-in.
class MockIntersectionObserver {
  observe = () => {};
  unobserve = () => {};
  disconnect = () => {};
}
// @ts-expect-error -- partial mock, only what the app actually calls
window.IntersectionObserver = MockIntersectionObserver;
