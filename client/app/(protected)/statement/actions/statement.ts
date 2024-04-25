'use server'

import { cookies } from "next/headers"
import { GetStatementResponseSchema, ListStatementResponseSchema } from "../validations"
import { revalidatePath } from "next/cache"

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

export const getStatement = async (id: number) => {

    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value
    const res = await fetch(`${process.env.API_BASE_URL}/statement/${id}`, {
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
            data: data,
            error: "Алдаа гарлаа"
        }
    }

    return {
        data: GetStatementResponseSchema.parse(data),
        error: null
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

export const generateReport = async (formData: FormData) => {
    const authCookie = cookies().get('sb-gexeoeuzpunjipdxkijc-auth-token')?.value

    const res = await fetch(`${process.env.API_BASE_URL}/report`, {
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