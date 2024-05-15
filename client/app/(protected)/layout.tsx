import Header from "@/components/header/index";
import { Toaster } from "sonner";
import UserNav from "@/components/user-nav";

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return <div className="w-full flex gap-8 py-16 justify-center self-start mx-8">
        <div>
            <Header />
            {children}
        </div>
        <UserNav />
        <Toaster />
    </div>
}