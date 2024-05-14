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
            className={`hover:underline ${route.href === pathName ? 'font-bold' : ' font-normal text-muted'}`}
        >
            {route.name}
        </Link>
    )
}
