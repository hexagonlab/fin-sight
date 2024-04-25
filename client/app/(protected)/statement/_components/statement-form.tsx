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
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { BANKS, statementFormSchema } from "../validations"
import { toast } from "sonner"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { PinBottomIcon, PinRightIcon } from "@radix-ui/react-icons"
import { validateFile } from "../actions/statement"
import { FType } from "@/lib/types"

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
            bank: 'tdb',
            file: undefined
        }
    })

    const fileRef = form.register("file");

    const onSubmit = async (values: z.infer<typeof statementFormSchema>) => {
        setLoading(true)
        const formData = new FormData();
        formData.set('file', values.file[0]);

        validateFile(formData).then(({data}) => {
            
            if (data.valid) {
                const tmp: FType = {
                    fileObject: values.file[0],
                    data: data.data
                }
                form.resetField('file')
                setFiles([...files, tmp])
                toast.success('Файл нэмэгдлээ')
            } else {
                toast.error('Процесс хийх боломжгүй файл байна!')
            }
            
        }).catch(err => {
            console.log(err)
            toast.error('Алдаа гарлаа!')
        }).finally(() => {
            setLoading(false)
        })

        
        
    }

    return (
        <Card>
            <CardHeader>
                <CardTitle className="text-center">Алхам 1</CardTitle>
            </CardHeader>
            <CardContent>
                <Form {...form}>
                    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8 max-w-xl flex-1">
                        {/* <FormField
                            control={form.control}
                            name="bank"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>Банк</FormLabel>
                                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                                        <FormControl>
                                            <SelectTrigger>
                                                <SelectValue placeholder="Choose bank" />
                                            </SelectTrigger>
                                        </FormControl>
                                        <SelectContent>
                                            {Object.entries(BANKS).map(([key, value]) => (
                                                <SelectItem key={key} value={key}>
                                                    {value}
                                                </SelectItem>
                                            ))}

                                        </SelectContent>
                                    </Select>
                                    <FormDescription>
                                        Банк сонгох
                                    </FormDescription>
                                    <FormMessage />
                                </FormItem>
                            )}
                        /> */}
                        <FormField
                            control={form.control}
                            name="file"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>Файл хуулах</FormLabel>
                                    <FormControl>
                                        <Input placeholder="pdf" type="file" {...fileRef} onChange={(event) => {

                                            field.onChange(event.target?.files?.[0] ?? undefined);

                                        }} accept="application/pdf" />
                                    </FormControl>
                                    <FormMessage />
                                    <FormDescription>
                                        Банкны хуулга файл хуулах. Зөвхөн pdf файлуудыг хүлээн авна.
                                    </FormDescription>
                                </FormItem>
                            )}
                        />
                        <div className="flex flex-col items-center">
                        <Button type="submit" loading={loading} >Нэмэх <PinBottomIcon className="ml-2 h-4 w-4"/> </Button>
                        </div>
                    </form>
                </Form>
            </CardContent>
        </Card>
    )
}
