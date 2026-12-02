import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { AppNavigation } from "@/components/app-navigation";
import { Providers } from "@/app/providers";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "SmartFreight",
  description: "Shipment delay assessment and logistics insights.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
      data-scroll-behavior="smooth"
    >
      <body className="flex min-h-screen flex-col">
        <Providers>
          <AppNavigation />
          <main className="flex flex-1 flex-col">{children}</main>
          <footer className="border-t border-white/8 px-4 py-5 text-center text-xs text-muted-foreground sm:px-6">
            Weather, traffic and news adjustments are rule-based.
          </footer>
        </Providers>
      </body>
    </html>
  );
}
