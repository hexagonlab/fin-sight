import { z } from "zod";

export const BANKS = {
    kb_ib: 'Хаан банк Интернет банк',
    kb_kiosk: 'Хаан банк Киоск',
    tdb: 'Худалдаа Хөгжлийн Банк',
    golomt: 'Голомт Банк',
    xac: 'Хас Банк',

}

export const formSchema = z.object({
    bank: z.string(),
    file: typeof window === 'undefined' ? z.any() : z
        .instanceof(FileList)
        .refine((file) => file?.length == 1, 'Заавал оруулах')
        .refine((file) => {
            const type = file?.[0]?.type
            console.log({ type })
            return type === 'application/pdf'
        }, 'Зөвхөн pdf файлуудыг хүлээн авна')
})

export const StatementSchema = z.object({
    balance: z.number(),
    branch_no: z.number(),
    datetime_column: z.string(),
    description: z.string(),
    transfer_account: z.number(),
    txn_amount: z.number(),
    type_1: z.string()
})

export type Statement = z.infer<typeof StatementSchema>