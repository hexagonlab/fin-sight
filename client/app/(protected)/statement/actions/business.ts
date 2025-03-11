'use server'

import { z } from "zod";
import { BusinessTypeSchema } from "../validations";
import { cookies } from "next/headers";

export const getBusinessTypes = async () => {
    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/business-types`, {
        headers: {
            'Authorization': `Bearer ${authCookie}`
        },
        method: 'GET',
        cache: 'no-store',
    }
    )
    const data = await res.json();

    if (!res.ok) {
        return {
            data: [],
            error: "Алдаа гарлаа"
        }
    }

    return {
        data: z.array(BusinessTypeSchema).default([]).parse(data),
        error: null
    }
}
