'use client'

import { z } from "zod"
import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { Button } from "@/components/ui/button"
import {
    Form,
    FormControl,
    FormField,
    FormItem,
    FormLabel,
    FormMessage,
} from "@/components/ui/form"
import {
    Select,
    SelectContent,
    SelectGroup,
    SelectItem,
    SelectLabel,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select"
import { Input } from "@/components/ui/input"
import { BusinessType, reportFormSchema } from "../validations"
import { Card, CardContent } from "@/components/ui/card"
import { useEffect, useState } from "react"
import { useRouter } from "next/navigation"
import { Label } from "@/components/ui/label"
import { TrashIcon } from "@radix-ui/react-icons"
import { FType } from "@/lib/types"
import { generateReport, uploadFile } from "../actions/statement"
import { toast } from "sonner"
import { Logos } from "@/components/logos"
import { getBusinessTypes } from "../actions/business"
import { groupBy } from "lodash"

interface ReportFormProps {
    files: FType[],
    setFiles: (files: FType[]) => void
}

type GroupedBusinessType = {
    [key: string]: BusinessType[]
}

export default function ReportForm({ files, setFiles }: ReportFormProps) {

    const [loading, setLoading] = useState(false)
    const [fileEmptyError, setFileEmptyError] = useState<string | null>(null)
    const [businessTypes, setBusinessTypes] = useState<GroupedBusinessType>()

    const router = useRouter()

    const form = useForm({
        resolver: zodResolver(reportFormSchema),
        defaultValues: {
            name: '',
            businessType: '',
        }
    })

    const onSubmit = async (values: z.infer<typeof reportFormSchema>) => {
        if (files.length < 1) {
            setFileEmptyError('Хамгийн багадаа 1 файл оруулах')
            return
        } else {
            setFileEmptyError(null)
        }
        setLoading(true)

        const results = await Promise.all(files.map(({ fileObject }) => {
            const formData = new FormData();
            formData.append('file', fileObject)
            return uploadFile(formData)
        }))
        const transformed = results.map(({ data }, idx) => { return { file_path: data.file_path, bank: files[idx].data.bank } })
        console.log("transformed", transformed);

        generateReport({
            name: values.name,
            businessType: values.businessType,
            file_paths: transformed
        }).then(({ data, error }) => {
            if (error) {
                toast.error(error)
                return
            }
            toast.success('Тайлан амжилттай үүслээ')
            router.push('/statement')
        }).catch((err) => {
            toast.error(err)
        }).finally(() => {
            setLoading(false)
        })
    }

    useEffect(() => {
        if (files.length >= 1) {
            setFileEmptyError(null)
        } else {
            setFileEmptyError('Хамгийн багадаа 1 файл оруулах')
        }

    }, [files])


    useEffect(() => {
        getBusinessTypes().then(({ data, error }) => {
            if (error) {
                toast.error(error)
                return
            }
            const grouped = groupBy(data, 'main_category')

            setBusinessTypes(grouped)
        }).catch((err) => {
            toast.error(err)
        })
    }, [])


    return (
        <Card className="rounded-3xl mt-9 flex gap-8 p-8">
            <div className="w-56 flex flex-col">
                <h2 className="text-2xl">алхам хоёр</h2>
                <div className="grow"></div>
                <h3 className=" text-5xl text-gray-400">02</h3>
            </div>
            <div className="flex flex-col grow">
                <Form {...form}>
                    <div className="mb-2">
                        <Label className={fileEmptyError ? 'text-red-500' : ''}>файлууд</Label>

                        <Card className="mt-2 shadow-none">
                            <CardContent className="flex flex-col gap-1 h-60 overflow-y-auto p-2 text-xs">
                                {files.length === 0 ? <div className="flex justify-center items-center flex-1 text-xl font-bold text-gray-400">Хоосон</div> : files.map(({ data }, index) => (
                                    <div key={index} className="flex items-start justify-between gap-2 rounded-md p-2 transition-all hover:bg-accent hover:text-accent-foreground">
                                        <div className="flex items-center">
                                            {Logos[data.bank as keyof typeof Logos]}
                                            <div className="space-y-1 text-ellipsis overflow-hidden ml-2">
                                                <p className="font-medium leading-none text-ellipsis overflow-hidden">{data.filename}</p>
                                                <p className="text-muted-foreground">
                                                    {data.username}
                                                </p>
                                                <p className="text-muted-foreground">
                                                    {data.start_date} ~ {data.end_date}
                                                </p>
                                            </div>
                                        </div>
                                        <Button variant="outline" size="icon" className="rounded-full border-rose-500" onClick={() => setFiles(files.filter((_, i) => i !== index))}>
                                            <TrashIcon className="h-4 w-4 text-rose-500 " />
                                        </Button>
                                    </div>
                                ))}


                            </CardContent>

                        </Card>
                        {fileEmptyError && <Label className="text-red-500 text-xs">{fileEmptyError}</Label>}
                    </div>
                    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-8 max-w-xl flex-1">

                        <FormField
                            control={form.control}
                            name="businessType"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>бизнесийн төрөл</FormLabel>
                                    <Select onValueChange={field.onChange} defaultValue={field.value}>
                                        <FormControl>
                                            <SelectTrigger>
                                                <SelectValue placeholder="Сонгох" />
                                            </SelectTrigger>
                                        </FormControl>
                                        <SelectContent>
                                            {businessTypes && Object.entries(businessTypes).map(([main_category, value]) => (
                                                <SelectGroup key={main_category}>
                                                    <SelectLabel>{main_category}</SelectLabel>
                                                    {value.map((businessType) => (
                                                        <SelectItem key={businessType.id} value={businessType.sub_category}>{businessType.sub_category}</SelectItem>
                                                    ))}
                                                </SelectGroup>
                                            ))}

                                        </SelectContent>
                                    </Select>
                                    <FormMessage />
                                </FormItem>
                            )}
                        />
                        <FormField
                            control={form.control}
                            name="name"
                            render={({ field }) => (
                                <FormItem>
                                    <FormLabel>тайлангийн нэр</FormLabel>
                                    <FormControl>
                                        <Input placeholder="Тайланд нэр өгөх" {...field} />
                                    </FormControl>
                                    <FormMessage />
                                </FormItem>
                            )}
                        />

                        <Button type="submit" loading={loading} className="rounded-3xl py-5 px-8 bg-background text-foreground border-gray-300 border hover:border-brand hover:bg-brand hover:text-background">Нэмэх</Button>

                    </form>
                </Form>
            </div>

        </Card>
    )
}
