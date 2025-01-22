'use server'

import { BankAccountSchema, FrequencySchema, LabelSummarySchema, ListStatementResponseSchema, StatementSchema, TxnDateRangeSchema } from "../validations"
import { revalidatePath } from "next/cache"
import { cookies } from "next/headers"
import { z } from 'zod'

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
        return {
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    revalidatePath('/statement')

    return {
        data: data,
        error: null
    }
}

export const getStatement = async (id: number, slug: string) => {

    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value
    const res = await fetch(`${process.env.API_BASE_URL}/statement/${id}/${slug}`, {
        headers: {
            'Authorization': `Bearer ${authCookie}`
        },
        method: 'GET',
    }
    )
    const data = await res.json();

    if (!res.ok) {
        console.error('aldaa garlaa', data)
        return {
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    if (slug == 'statement') {
        return {
            data: z.object({
                statement: StatementSchema
            }).parse(data),
            error: null
        }
    } else if (slug == 'label_summary') {
        return {
            data: z.object({
                expenses: z.array(LabelSummarySchema),
                incomes: z.array(LabelSummarySchema),
            }).parse(data),
            error: null
        }
    } else if (slug == 'transaction_date_range') {
        return {
            data: z.object({
                transaction_date_range: TxnDateRangeSchema.optional(),
            }).parse(data),
            error: null
        }
    } else if (slug == 'bank_accounts') {
        return {
            data: z.object({
                bank_accounts: z.array(BankAccountSchema).default([]),
            }).parse(data),
            error: null
        }
    } else if (slug == 'frequency') {
        return {
            data: z.object({
                expense_frequency: z.array(FrequencySchema).default([]),
                income_frequency: z.array(FrequencySchema).default([]),
            }).parse(data),
            error: null
        }
    }

    return {
        data: null,
        error: 'wrong slug or empty'
    }
}

export const getStatements = async () => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/statement`, {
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
        data: ListStatementResponseSchema.parse(data),
        error: null
    }
}

export const validateFile = async (formData: FormData) => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/validate`, {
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
        return {
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    revalidatePath('/statement')

    return {
        data: data,
        error: null
    }
}

export const generateReport = async (body: {
    name: string,
    businessType: string,
    file_paths: string[]
}) => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/report`, {
        headers: {
            'Authorization': `Bearer ${authCookie}`,
            "Content-Type": "application/json"
        },
        method: 'POST',
        body: JSON.stringify(body),
        cache: 'no-store',
    }
    )
    const data = await res.json();

    if (!res.ok) {
        return {
            data: null,
            error: data.message
        }
    }

    revalidatePath('/statement')

    return {
        data: data,
        error: null
    }
}

export const deleteStatement = async (id: number) => {

    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value
    const res = await fetch(`${process.env.API_BASE_URL}/statement/${id}`, {
        headers: {
            'Authorization': `Bearer ${authCookie}`
        },
        method: 'DELETE',
        cache: 'no-store',
    }
    )
    const data = await res.json();

    if (!res.ok) {
        return {
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    revalidatePath('/statement')

    return {
        data: data,
        error: null
    }
}

export const uploadFile = async (formData: FormData) => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/upload`, {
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
        return {
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    revalidatePath('/statement')

    return {
        data: data,
        error: null
    }
}