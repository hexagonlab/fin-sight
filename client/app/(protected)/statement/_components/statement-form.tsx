'use client'

import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Button } from "@/components/ui/button"
import {
    Form,
    FormControl,
    FormDescription,
    FormField,
    FormItem,
    FormLabel,
    FormMessage,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { statementFormSchema } from "../validations"
import { toast } from "sonner"
import { Card } from "@/components/ui/card"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { validateFile } from "../actions/statement"
import { FType } from "@/lib/types"
import { Select, SelectItem, SelectContent, SelectTrigger, SelectValue } from "@/components/ui/select"

interface StatementFormProps {
    setFiles: (files: FType[]) => void,
    files: FType[]
}

export default function StatementForm({ setFiles, files }: StatementFormProps) {
    const [loading, setLoading] = useState(false)
    const router = useRouter()
    const form = useForm({
        resolver: zodResolver(statementFormSchema),
        defaultValues: {
            bank: undefined,
            file: undefined
        }
    })

    const fileRef = form.register("file");

    const onSubmit = async (values: z.infer<typeof statementFormSchema>) => {
        setLoading(true)
        const formData = new FormData();
        formData.set('file', values.file[0]);

        validateFile(formData).then(({ data, error }) => {
            if (error) {
                toast.error('Процесс хийх боломжгүй файл байна!')
            } else {
                if (data.valid) {
                    const tmp: FType = {
                        fileObject: values.file[0],
                        data: data.data
                    }
                    form.reset()
                    setFiles([...files, tmp])
                    toast.success('Файл нэмэгдлээ')
                } else {
                    if (values.bank) {
                        console.log(values.bank)
                        const tmp: FType = {
                            fileObject: values.file[0],
                            data: {
                                bank: values.bank,
                                start_date: '',
                                end_date: '',
                                filename: true,
                                username: 'unknown'
                            }
                        }
                        form.reset()
                        setFiles([...files, tmp])
                        toast.success('Файл нэмэгдлээ')
                    } else {
                        toast.error("Банк таниагүй тул банкны төрлөө сонгоно уу")
                    }
                }
            }
        }).catch(err => {
            console.log(err)
            toast.error('Алдаа гарлаа!')
        }).finally(() => {
            setLoading(false)
        })
    }

    return (
        <Card className="rounded-3xl mt-9 flex gap-8 p-8">
            <div className="w-56 flex flex-col">
                <h2 className="text-2xl">алхам нэг</h2>
                <div className="grow"></div>
                <h3 className=" text-5xl text-gray-400">01</h3>
            </div>
            <div className="grow">
                <Form {...form}>
                    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8 max-w-xl flex-1">
                        <FormField
                            control={form.control}
                            name="file"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel className="font-neue">Файл хуулах</FormLabel>
                                    <FormControl>
                                        <Input placeholder="pdf" type="file" {...fileRef} onChange={(event) => {
                                            field.onChange(event.target?.files ?? undefined);
                                        }} accept="application/pdf, application/vnd.openxmlformats-officedocument.spreadsheetml.sheet, application/vnd.ms-excel" />
                                    </FormControl>
                                    <FormMessage />
                                    <FormDescription>
                                        Банкны хуулга файл хуулах. <br />Зөвхөн pdf файлуудыг хүлээн авна.
                                    </FormDescription>
                                </FormItem>
                            )}
                        />

                        <FormField
                            control={form.control}
                            name="bank"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel className="font-neue">Банк сонгох</FormLabel>
                                    <FormControl>
                                        <Select name={field.name} value={field.value} onValueChange={field.onChange}>
                                            <SelectTrigger className="w-[180px]">
                                                <SelectValue placeholder="Select a bank" />
                                            </SelectTrigger>
                                            <SelectContent>
                                                <SelectItem value="kb">Khan Bank</SelectItem>
                                                <SelectItem value="golomt">Golomt Bank</SelectItem>
                                                <SelectItem value="tdb">TDB</SelectItem>
                                                <SelectItem value="xac">Xac Bank</SelectItem>
                                                <SelectItem value="sb">State Bank</SelectItem>
                                                <SelectItem value="arig">Arig Bank</SelectItem>
                                                <SelectItem value="capitron">Capitron Bank</SelectItem>
                                                <SelectItem value="mbank">M Bank</SelectItem>
                                            </SelectContent>
                                        </Select>
                                    </FormControl>
                                    <FormMessage />
                                    <FormDescription>
                                        Банк сонгох. {field.value}
                                    </FormDescription>
                                </FormItem>
                            )}
                        />

                        <Button type="submit" loading={loading} className="rounded-3xl px-8 py-5 bg-background text-foreground border-gray-300 border hover:border-brand hover:bg-brand hover:text-background">Нэмэх</Button>
                    </form>
                </Form>
            </div>
        </Card>
    )
}
