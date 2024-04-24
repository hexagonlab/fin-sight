"use client"

import { ColumnDef } from "@tanstack/react-table"
import { Statement } from "../validations"
import { DataTableColumnHeader } from "@/components/ui/data-table/data-table-column-header"
import { Badge } from "@/components/ui/badge"
import { format } from "date-fns"
import { Button } from "@/components/ui/button"
import { TrashIcon } from "@radix-ui/react-icons"
import {
    Tooltip,
    TooltipContent,
    TooltipProvider,
    TooltipTrigger,
  } from "@/components/ui/tooltip"
import { deleteStatement } from "../actions/statement"

export const stsColumns: ColumnDef<Statement>[] = [

    {
        accessorKey: "created_at",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Үүсгэсэн огноо" className="pl-2 w-56" />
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
                    <TooltipProvider>
                        <Tooltip>
                            <TooltipTrigger asChild>
                            <Button variant={'outline'} size={'xs'} className=" rounded-full border-rose-400" onClick={() => deleteStatement(row.original.id)}>
                                            <TrashIcon className=" w-4 h-4 text-rose-500" />
                                        </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                                <p>Устгах</p>
                            </TooltipContent>
                        </Tooltip>
                    </TooltipProvider> 
                </div>
            )
        }
    }
]
