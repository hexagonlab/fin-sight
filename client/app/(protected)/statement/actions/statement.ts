'use server'

import { cookies } from "next/headers"
import { GetStatementResponseSchema, IncomeExpenseSummarySchema, ListStatementResponseSchema, Statement, StatementSchema } from "../validations"
import { z } from "zod"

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
            data: null,
            error: "Алдаа гарлаа"
        }
    }

    return {
        data: ListStatementResponseSchema.parse(data),
        error: null
    }
}