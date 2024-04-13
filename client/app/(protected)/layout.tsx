import Header from "@/components/header/index";
import Footer from "@/components/footer/index";
import { Toaster } from "sonner";

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return <div className="flex-1 w-full flex flex-col gap-8 items-center">
        <Header />
        {children}
        <Footer />
        <Toaster />
    </div>
}