'use client'

import Link from "next/link"
import { usePathname } from "next/navigation"

type TProps = {
    route: {
        name: string
        href: string
    }
}


export default function NavLink({ route }: TProps) {
    const pathName = usePathname()
    return (
        <Link key={route.href}
            href={route.href}
            className={`hover:opacity-100 transition ease-out delay-200 font-semibold ${route.href === pathName ? ' opacity-100' : ' opacity-50'}`}
        >
            <h2>{route.name}</h2>
        </Link>
    )
}
