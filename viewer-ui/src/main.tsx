import { StrictMode } from "react";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./style.css";

// The first render is synchronous so that the key listener (useCommands) is attached before the page's load
// event: a key pressed as soon as the page has loaded is not lost.
const root = createRoot(document.getElementById("root")!);
flushSync(() =>
  root.render(
    <StrictMode>
      <App />
    </StrictMode>,
  ),
);
