import React from 'react'

export default function Footer() {
    return (
        <footer className="w-full border-t border-t-foreground/10 p-8 flex justify-center text-center text-xs">
            <p>
                Powered by{" "}
                <a
                    href="https://gopay.mn/"
                    target="_blank"
                    className="font-bold hover:underline"
                    rel="noreferrer"
                >
                    GoPay
                </a>
            </p>
        </footer>
    )
}
