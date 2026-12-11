import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
import "@fontsource/ibm-plex-sans/latin-400-italic.css";
import "@fontsource/ibm-plex-sans-devanagari/devanagari-400.css";
import "@fontsource/ibm-plex-sans-devanagari/devanagari-600.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource-variable/source-serif-4/opsz.css";
import "./styles/index.css";
import { App } from "./app/App";
const DesignPage = lazy(() => import("./app/DesignPage").then((m) => ({ default: m.DesignPage })));

const client = new QueryClient({ defaultOptions: { queries: { refetchOnWindowFocus: false } } });
const design = location.hash.startsWith("#/design");

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>{design ? (
      <Suspense fallback={null}>
        <DesignPage />
      </Suspense>
    ) : (
      <App />
    )}</QueryClientProvider>
  </StrictMode>,
);
