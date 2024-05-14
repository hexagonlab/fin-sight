import { Inter as FontSans } from "next/font/google"
import "./globals.css";
import { cn } from "@/lib/utils";

const defaultUrl = process.env.VERCEL_URL
  ? `https://${process.env.VERCEL_URL}`
  : "http://localhost:3000";

export const metadata = {
  metadataBase: new URL(defaultUrl),
  title: "Fin-sight",
  description: "Дансны хуулганы анализ",
};

const fontSans = FontSans({
  subsets: ["latin"],
  variable: "--font-sans",
})

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={cn('" bg-gray-500 font-sans antialiased text-foreground"', fontSans.variable)}>
        <main className="min-h-screen flex items-start justify-center bg-gray-50 ">
          {children}
        </main>
      </body>
    </html>
  );
}
