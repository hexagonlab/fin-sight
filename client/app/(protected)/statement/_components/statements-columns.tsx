"use client"

import { ColumnDef } from "@tanstack/react-table"
import { Statement } from "../validations"
import { DataTableColumnHeader } from "@/components/ui/data-table/data-table-column-header"
import { Badge } from "@/components/ui/badge"
import { format } from "date-fns"
import { Button } from "@/components/ui/button"
import { InfoCircledIcon, TrashIcon } from "@radix-ui/react-icons"
import { deleteStatement } from "../actions/statement"
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
    AlertDialogTrigger,
} from "@/components/ui/alert-dialog"
import Link from "next/link"
import { Logos } from "@/components/logos"
import { groupBy } from "lodash"

export const stsColumns: ColumnDef<Statement>[] = [

    {
        accessorKey: "created_at",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Үүсгэсэн огноо" className="pl-2 w-36" />
        ),
        cell: ({ row }) => {
            const val = row.original.created_at

            return <div className="text-xs font-medium pl-2">{format(new Date(val), "yyyy-MM-dd HH:mm:ss")}</div>
        },
    },
    {
        accessorKey: "name",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Тайлангийн нэр" className="" />
        ),
        cell: ({ row }) => {
            const val = row.original.name

            return <div className="text-xs font-medium">{val}</div>
        },
    },
    {
        accessorKey: "business_type",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Бизнесийн төрөл" className="" />
        ),
        cell: ({ row }) => {
            const val = row.original.business_type

            return <div className="text-xs font-medium">{val}</div>
        },
    },
    {
        accessorKey: "files",
        enableSorting: false,
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Файлууд" className=" w-36" />
        ),
        cell: ({ row }) => {
            const values = row.original.files
            const grouped = groupBy(values, ({ bank }) => bank)

            return <div className="text-xs font-medium space-y-1">{Object.entries(grouped).map(([k, v], idx) => <div key={`f-${idx}`} className="flex items-center">
                <Badge variant="outline" className="text-xs font-medium text-muted-foreground">{Logos[k as keyof typeof Logos]}</Badge>
                <div className="ml-1">{v?.length} ширхэг</div>
            </div>)} </div>
        },
    },
    {
        accessorKey: "status",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Төлөв" className="" />
        ),
        cell: ({ row }) => {
            const val = row.original.status

            const labels = {
                "PROCESSED": <Badge variant="default" className="text-xs font-medium bg-emerald-400 hover:bg-emerald-500">Бэлэн болсон</Badge>,
                "FAILED": <Badge variant="default" className="text-xs font-medium bg-rose-400 hover:bg-rose-500">Алдаа гарсан</Badge>,
                "PROCESSING": <Badge variant="default" className="text-xs font-medium bg-orange-400 hover:bg-orange-500">Тооцоолол хийгдэж буй</Badge>
            }

            return labels[val as keyof typeof labels]
        },
    },
    {
        id: "actions",
        enableHiding: false,
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="" className="" />
        ),
        cell: ({ row }) => {
            return (
                <div className="flex gap-2">
                    <Button asChild variant={'outline'} size={'sm'} className="border-blue-400">
                        <Link href={`/statement/${row.original.id}`} className="flex">
                            <InfoCircledIcon className=" w-4 h-4 text-blue-500" /> <span className="text-xs ml-1">Үзэх</span>
                        </Link>
                    </Button>
                    <AlertDialog>
                        <AlertDialogTrigger asChild>
                            <Button variant={'outline'} size={'sm'} className=" border-rose-400 flex" >
                                <TrashIcon className=" w-4 h-4 text-rose-500" /> <span className="text-xs ml-1">Устгах</span>
                            </Button>
                        </AlertDialogTrigger>
                        <AlertDialogContent>
                            <AlertDialogHeader>
                                <AlertDialogTitle>Устгахдаа итгэлтэй байна уу?</AlertDialogTitle>
                                <AlertDialogDescription>
                                    Энэ үйлдлийг буцаах боломжгүй.
                                </AlertDialogDescription>
                            </AlertDialogHeader>
                            <AlertDialogFooter>
                                <AlertDialogCancel>Цуцлах</AlertDialogCancel>
                                <AlertDialogAction onClick={() => deleteStatement(row.original.id)}>Устгах</AlertDialogAction>
                            </AlertDialogFooter>
                        </AlertDialogContent>
                    </AlertDialog>
                </div>
            )
        }
    }
]
