import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "PeopleOps · Meridian", description: "Your workplace knowledge, connected." };
export default function RootLayout({ children }: Readonly<{children: React.ReactNode}>) {
  return <html lang="en"><body>{children}</body></html>;
}
