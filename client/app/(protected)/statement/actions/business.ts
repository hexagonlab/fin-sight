'use server'

import { z } from "zod";
import { BusinessTypeSchema } from "../validations";
import { auth } from "@/auth";

export const getBusinessTypes = async () => {
    const session = await auth()

    const res = await fetch(`${process.env.API_BASE_URL}/business-types`, {
        headers: {
            'Authorization': `Bearer ${session?.user.access_token}`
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

    console.log(z.array(BusinessTypeSchema).default([]).parse(data))
    return {
        data: z.array(BusinessTypeSchema).default([]).parse(data),
        error: null
    }
}
