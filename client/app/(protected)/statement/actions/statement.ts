'use server'

import { BankAccountSchema, FrequencySchema, LabelSummarySchema, ListStatementResponseSchema, StatementSchema, TxnDateRangeSchema } from "../validations"
import { revalidatePath } from "next/cache"
import { cookies } from "next/headers"
import { z } from 'zod'

export const analyzeStatement = async (formData: FormData) => {
    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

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

// Utility function to fetch data
const fetchData = async (url: string, authToken: string | undefined) => {
    const res = await fetch(url, {
        headers: {
            'Authorization': `Bearer ${authToken}`
        },
        method: 'GET',
    });

    const data = await res.json();

    if (!res.ok) {
        console.error('aldaa garlaa', data);
        return {
            data,
            error: "Алдаа гарлаа"
        };
    }

    return { data, error: null };
};

// New slug-specific functions
export const getStatementStatement = async (id: number) => {
    const authToken = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
    const url = `${process.env.API_BASE_URL}/statement/${id}/statement`;
    const { data, error } = await fetchData(url, authToken);

    if (error) return { data, error };

    try {
        return { data: z.object({ statement: StatementSchema }).parse(data), error: null };
    } catch (parseError) {
        console.error('Parsing error:', parseError);
        return { data: null, error: 'Parsing failed' };
    }
};

export const getStatementLabelSummary = async (id: number) => {
    const authToken = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
    const url = `${process.env.API_BASE_URL}/statement/${id}/label_summary`;
    const { data, error } = await fetchData(url, authToken);

    if (error) return { data, error };

    try {
        return {
            data: z.object({
                expenses: z.array(LabelSummarySchema),
                incomes: z.array(LabelSummarySchema),
            }).parse(data),
            error: null
        };
    } catch (parseError) {
        console.error('Parsing error:', parseError);
        return { data: null, error: 'Parsing failed' };
    }
};

export const getStatementTransactionDateRange = async (id: number) => {
    const authToken = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
    const url = `${process.env.API_BASE_URL}/statement/${id}/transaction_date_range`;
    const { data, error } = await fetchData(url, authToken);

    if (error) return { data, error };
    console.log('daterange ', data)
    try {
        return {
            data: data != null ? z.object({
                transaction_date_range: TxnDateRangeSchema.nullable(),
            }).parse(data) : null,
            error: null
        };
    } catch (parseError) {
        console.error('Parsing error:', parseError);
        return { data: null, error: 'Parsing failed' };
    }
};

export const getStatementBankAccounts = async (id: number) => {
    const authToken = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
    const url = `${process.env.API_BASE_URL}/statement/${id}/bank_accounts`;
    const { data, error } = await fetchData(url, authToken);

    if (error) return { data, error };

    try {
        return {
            data: z.object({
                bank_accounts: z.array(BankAccountSchema).default([]),
            }).parse(data),
            error: null
        };
    } catch (parseError) {
        console.error('Parsing error:', parseError);
        return { data: null, error: 'Parsing failed' };
    }
};

export const getStatementFrequency = async (id: number) => {
    const authToken = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
    const url = `${process.env.API_BASE_URL}/statement/${id}/frequency`;
    const { data, error } = await fetchData(url, authToken);

    if (error) return { data, error };

    try {
        return {
            data: z.object({
                expense_frequency: z.array(FrequencySchema).default([]),
                income_frequency: z.array(FrequencySchema).default([]),
            }).parse(data),
            error: null
        };
    } catch (parseError) {
        console.error('Parsing error:', parseError);
        return { data: null, error: 'Parsing failed' };
    }
};

export const getStatements = async () => {
    const authCookie = await cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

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
    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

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
    file_paths: { file_path: string, bank: string }[]
}) => {
    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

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

    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value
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
    const authCookie = cookies().get('sb-losjytnegeuszcqlhfit-auth-token')?.value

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