import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Infome — Clothing Discovery",
  description: "Find clothing by style, image, fabric, and location.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
