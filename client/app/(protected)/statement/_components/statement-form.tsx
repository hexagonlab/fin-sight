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
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useState } from "react"
import { useRouter } from "next/navigation"
import { PinBottomIcon } from "@radix-ui/react-icons"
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

        validateFile(formData).then(({data, error}) => {
            console.log({data, error})
            if (error) {
                toast.error('Процесс хийх боломжгүй файл байна!')
            } else{
                if (data.valid) {
                    const tmp: FType = {
                        fileObject: values.file[0],
                        data: data.data
                    }
                    form.reset()
                    setFiles([...files, tmp])
                    toast.success('Файл нэмэгдлээ')
                } else {
                    toast.error('Процесс хийх боломжгүй файл байна!')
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
                <h1>Алхам нэг</h1>
                <div className="grow"></div>
                <div className=" text-4xl">01</div>
            </div>
            <div className="grow">
                <Form {...form}>
                    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8 max-w-xl flex-1">
                        <FormField
                            control={form.control}
                            name="file"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>Файл хуулах</FormLabel>
                                    <FormControl>
                                        <Input placeholder="pdf" type="file" {...fileRef} onChange={(event) => {

                                            field.onChange(event.target?.files ?? undefined);

                                        }} accept="application/pdf" />
                                    </FormControl>
                                    <FormMessage />
                                    <FormDescription>
                                        Банкны хуулга файл хуулах. <br />Зөвхөн pdf файлуудыг хүлээн авна.
                                    </FormDescription>
                                </FormItem>
                            )}
                        />
                        
                        <Button type="submit" loading={loading} className="rounded-3xl bg-background text-foreground border-gray-300 border hover:border-foreground hover:bg-foreground hover:text-background">Нэмэх <PinBottomIcon className="ml-2 h-4 w-4"/> </Button>
                        
                    </form>
                </Form>
            </div>
        </Card>
    )
}
