import { Icons } from "../icons";
import { routes } from "./data";
import NavLink from "./nav-link";

export default function Index() {

    return (
        <nav className="w-full flex bg-foreground rounded-3xl text-background h-20">
            <div className="w-full flex items-center px-4 py-8 text-sm">
                {<Icons.logo className="-ml-12 h-8 fill-background"/>}
                <div className="flex grow items-center gap-12 ml-16">
                    {
                        routes.map((route, idx) => (
                            <NavLink route={route} key={idx} />
                        ))
                    }
                </div>
            </div>
        </nav>
    )
}
