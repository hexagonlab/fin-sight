import { z } from "zod";

export const BANKS = {
    tdb: 'Худалдаа Хөгжлийн Банк',
    tdb_qr: 'Худалдаа Хөгжлийн Банк',
    tdb_no_qr: 'Худалдаа Хөгжлийн Банк',
    kb: 'Хаан банк',
    kb_ib: 'Хаан банк',
    kb_kiosk: 'Хаан банк',
    golomt: 'Голомт Банк',
    golomt_pos: 'Голомт Банк',
    golomt_digital: 'Голомт Банк',
    sb: 'Төрийн банк',
    sb_mini: 'Төрийн банк',
    xac: 'Хас Банк',
    arig: 'Ариг Банк',
    capitron: 'Капитрон банк',
    chinggis: 'Чингис банк',
    mbank: 'М банк',
    trans: 'Транс банк',
}

export const BUSINESS_TYPES = {
    service: 'Үйлчилгээ',
    ecommerce: 'Онлайн xудалдаа',
    other: 'Бусад',
}

export const StatementFileSchema = z.object({
    bank: z.string(),
    file_name: z.string(),
    start_date: z.string(),
    end_date: z.string(),
})

export const statementFormSchema = z.object({
    bank: z.string().optional(),
    file: typeof window === 'undefined' ? z.any() : z
        .instanceof(FileList)
        .refine((file) => file?.length == 1, 'Заавал оруулах')
        .refine((file) => {
            const type = file?.[0]?.type
            return type === 'application/pdf' || type === 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' || type === 'application/vnd.ms-excel' || type === 'text/csv'

        }, 'Зөвхөн pdf, csv, excel файлуудыг хүлээн авна')
})

export const reportFormSchema = z.object({
    name: z.string().trim().min(1, { message: "Заавал оруулах" }),
    businessType: z.string().trim().min(1, { message: "Заавал оруулах" }),
})

export const TxnDateRangeSchema = z.object({
    min_txn_date: z.string(),
    max_txn_date: z.string(),
})

export const BankAccountSchema = z.object({
    bank: z.string(),
    user_account_no: z.string(),
    last_name: z.string(),
    first_name: z.string(),
})

export const TransactionSchema = z.object({
    id: z.number(),
    statement_id: z.number(),
    created_at: z.string(),
    txn_date: z.string(),
    txn_amount: z.number().nullable().default(0),
    txn_type: z.string().nullable().default(""),
    txn_label: z.string().nullable().default(""),
    txn_description: z.string().nullable().default(""),
    balance: z.number().nullable().default(0),
    transfer_acc_no: z.string().nullable().default(""),
    transfer_acc_name: z.string().nullable().default(""),
    branch_no: z.string(),
    bank: z.string(),
})

export const StatementSchema = z.object({
    id: z.number(),
    created_at: z.string(),
    name: z.string(),
    status: z.string(),
    business_type: z.string(),
    files: z.array(StatementFileSchema),
    transactions: z.array(TransactionSchema).default([]),
})

export const LabelSummarySchema = z.object({
    user_id: z.string().uuid(),
    statement_id: z.number(),
    txn_type: z.string(),
    txn_label: z.string(),
    txn_amount: z.number(),
    txn_month: z.number(),
    txn_year: z.number(),
})

export const FrequencySchema = z.object({
    transfer_acc_no: z.string(),
    transfer_acc_name: z.string(),
    total_amount: z.number(),
    transaction_frequency: z.number()
})

export const GetStatementResponseSchema = z.object({
    statement: StatementSchema,
    expenses: z.array(LabelSummarySchema).default([]),
    incomes: z.array(LabelSummarySchema).default([]),
    transaction_date_range: TxnDateRangeSchema.optional(),
    bank_accounts: z.array(BankAccountSchema).default([]),
    expense_frequency: z.array(FrequencySchema).default([]),
    income_frequency: z.array(FrequencySchema).default([]),
})

export const BusinessTypeSchema = z.object({
    id: z.number(),
    main_category: z.string(),
    sub_category: z.string(),
    is_enabled: z.boolean(),
    created_at: z.string(),
})

export const ListStatementResponseSchema = z.array(StatementSchema)

export type Statement = z.infer<typeof StatementSchema>
export type Transaction = z.infer<typeof TransactionSchema>
export type LabelSummary = z.infer<typeof LabelSummarySchema>
export type GetStatementResponse = z.infer<typeof GetStatementResponseSchema>
export type ListStatementResponse = z.infer<typeof ListStatementResponseSchema>
export type Income = LabelSummary
export type Expense = LabelSummary
export type Fee = LabelSummary
export type TxnDateRange = z.infer<typeof TxnDateRangeSchema>
export type BankAccount = z.infer<typeof BankAccountSchema>
export type StatementFile = z.infer<typeof StatementFileSchema>
export type BusinessType = z.infer<typeof BusinessTypeSchema>
export type Frequency = z.infer<typeof FrequencySchema>
export type IncomeFrequency = z.infer<typeof FrequencySchema>
export type ExpenseFrequency = z.infer<typeof FrequencySchema>