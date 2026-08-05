import type { Metadata } from "next";
import { Geist } from "next/font/google";
import "./globals.css";

const geist = Geist({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "DMyou — Turn comments into customers",
  description: "Instagram DM automation built for creators who want to turn every comment into a qualified lead.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body className={geist.className}>{children}</body></html>;
}
