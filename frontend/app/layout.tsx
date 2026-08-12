import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "MedTwinAI",
  description: "Clinical decision-support prototype",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
