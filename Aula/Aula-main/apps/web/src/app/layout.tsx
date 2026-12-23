import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Suspense } from "react";
import { Manrope, Newsreader } from "next/font/google";
import "./globals.css";
import { DemoProvider } from "@/components/providers/demo-provider";
import { AppShell } from "@/components/layout/app-shell";
import { ToastStack } from "@/components/ui/toast-stack";

const manrope = Manrope({
  variable: "--font-manrope",
  subsets: ["latin"],
  display: "swap",
});

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  display: "swap",
});

export const metadata: Metadata = {
  title: {
    default: "Aula — Learning, beautifully organized",
    template: "%s · Aula",
  },
  description: "A calm, connected learning space for courses, assessments, and academic progress.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-scroll-behavior="smooth" className={`${manrope.variable} ${newsreader.variable}`}>
      <body>
        <DemoProvider>
          <Suspense fallback={<div className="app-loading" aria-label="Loading Aula"><span /><span /><span /></div>}>
            <AppShell>{children}</AppShell>
          </Suspense>
          <ToastStack />
        </DemoProvider>
      </body>
    </html>
  );
}
