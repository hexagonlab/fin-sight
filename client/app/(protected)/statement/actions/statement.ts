'use server'

import { cookies } from "next/headers"
import { Statement } from "../validations"

export const analyzeStatement = async (formData: FormData) => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const bank = formData.get('bank')


    const res = await fetch(`${process.env.API_BASE_URL}/statement/${bank}`, {
        headers: {
            'Authorization': `Bearer ${authCookie}`
        },
        method: 'POST',
        body: formData,
        cache: 'no-store',
    }
    )
    const data = await res.json();

    if (!res.ok) {
        throw new Error(data.message || "Алдаа гарлаа");
    }

    return {
        data: data.data as Statement[],
        error: null
    }
}