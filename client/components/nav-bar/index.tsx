import Link from "next/link";
import AuthButton from "../AuthButton";
import { routes } from "./data";
import NavLink from "./nav-link";

export default function Index() {

    return (
        <nav className="w-full flex border-b border-b-foreground/10 h-16">
            <div className="w-full flex justify-between items-center p-4 text-sm">
                <div className="flex items-center gap-4">
                    {
                        routes.map((route, idx) => (
                            <NavLink route={route} key={idx} />
                        ))

                    }
                </div>
                <AuthButton />
            </div>
        </nav>
    )
}
