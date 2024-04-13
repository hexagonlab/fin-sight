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
import { BANKS, Statement, formSchema } from "../validations"
import { analyzeStatement } from "../actions/statement"
import { toast } from "sonner"
import { Card } from "@/components/ui/card"

type TProps = {
    callback: (data: Statement[]) => void
    loading: boolean,
    setLoading: (loading: boolean) => void
}

export default function StatementForm({ callback, loading, setLoading }: TProps) {


    const form = useForm({
        resolver: zodResolver(formSchema),
        defaultValues: {
            bank: 'kb_ib',
            file: undefined
        }
    })

    const fileRef = form.register("file");

    const onSubmit = async (values: z.infer<typeof formSchema>) => {
        setLoading(true)
        const formData = new FormData();
        formData.set('bank', values.bank);
        formData.set('file', values.file[0]);

        analyzeStatement(formData).then((res) => {
            callback(res.data)
            toast.success('Амжилттай')
            setLoading(false)
        }).catch((err) => {
            console.log({ err })
            toast.error(err)
            setLoading(false)
        })
    }

    return (
        <Card className="p-4 flex-col">
            <Form {...form}>
                <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8 max-w-xs flex-1">
                    <FormField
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
                    />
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
                    <Button type="submit" loading={loading} >Submit</Button>
                </form>
            </Form>
        </Card>
    )
}
