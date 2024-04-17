"use client"

import { ColumnDef } from "@tanstack/react-table"
import { Statement, Transaction } from "../validations"
import { DataTableColumnHeader } from "@/components/ui/data-table/data-table-column-header"
import { Badge } from "@/components/ui/badge"
import { format } from "date-fns"

export const columns: ColumnDef<Transaction>[] = [

    // {
    //     accessorKey: "txn_type",
    //     header: ({ column }) => (
    //         <DataTableColumnHeader column={column} title="Төрөл" className="p-2" />
    //     ),
    //     cell: ({ row }) => {
    //         const val = row.original.txn_type

    //         if (val == 'Expense') {
    //             return <Badge variant="default" className="text-xs font-medium bg-red-400 hover:bg-red-500">Зарлага</Badge>
    //         }

    //         return <Badge variant="default" className="text-xs font-medium bg-green-400 hover:bg-green-500">Орлого</Badge>
    //     },
    // },
    {
        accessorKey: "txn_label",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Ангилал" className="p-2 w-32" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_label

            const labels = {
                "Other Income": <Badge variant="default" className="text-xs font-medium bg-emerald-400 hover:bg-emerald-500">Бусад орлого</Badge>,
                "Other Expense": <Badge variant="default" className="text-xs font-medium bg-rose-400 hover:bg-rose-500">Бусад зарлага</Badge>,
                "fee": <Badge variant="default" className="text-xs font-medium bg-indigo-400 hover:bg-indigo-500">Шимтгэл</Badge>,
                "Pos Income": <Badge variant="default" className="text-xs font-medium bg-violet-400 hover:bg-violet-500">ПОС орлого</Badge>
            }

            return labels[val as keyof typeof labels]
        },
    },
    {
        accessorKey: "txn_date",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Огноо" className="p-2 w-56" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_date

            return <div className="text-xs font-medium">{format(new Date(val), "yyyy-MM-dd HH:mm:ss")}</div>
        },
    },
    {
        accessorKey: "txn_amount",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Мөнгөн дүн" className="p-2" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_amount
            const formatted = new Intl.NumberFormat("en-US", {
                style: "currency",
                currency: "USD",
            }).format(val).replace(/\$/, "")

            return <div className="text-xs font-medium text-right">{formatted} ₮</div>
        },
    },
    // {
    //     accessorKey: "balance",
    //     header: ({ column }) => (
    //         <DataTableColumnHeader column={column} title="Balance" />
    //     ),
    //     cell: ({ row }) => {
    //         const amount = parseFloat(row.getValue("balance"))
    //         const formatted = new Intl.NumberFormat("en-US", {
    //             style: "currency",
    //             currency: "USD",
    //         }).format(amount).replace(/\$/, "₮ ")

    //         return <div className="text-xs font-medium">{formatted}</div>
    //     },
    // },


    {
        accessorKey: "txn_description",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Гүйлгээний утга" className="p-2" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_description

            return <div className="text-xs font-medium">{val}</div>
        },
    },

]
