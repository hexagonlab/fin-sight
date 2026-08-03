'use server'

import { z } from "zod";
import { BusinessTypeSchema } from "../validations";
import { createClient } from "@/utils/supabase/server";

const getAuthHeader = async () => {
    const supabase = createClient();
    const {
        data: { session },
    } = await supabase.auth.getSession();

    if (!session?.access_token) {
        return "";
    }

    return `Bearer ${session.access_token}`;
};

export const getBusinessTypes = async () => {
    const authorization = await getAuthHeader();

    const res = await fetch(`${process.env.API_BASE_URL}/business-types`, {
        headers: {
            'Authorization': authorization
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
