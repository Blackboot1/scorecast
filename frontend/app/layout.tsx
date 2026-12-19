import type { ReactNode } from "react";

export const metadata = {
  title: "ScoreCast — Exact-Score Predictions on GenLayer",
  description:
    "Predict exact football scores and earn tiered points, settled trustlessly by GenLayer consensus reading real results.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body
        style={{
          margin: 0,
          fontFamily: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif",
          background: "#0b1020",
          color: "#e8ecf8",
        }}
      >
        {children}
      </body>
    </html>
  );
}
