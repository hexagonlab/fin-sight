"use client"

import { ColumnDef } from "@tanstack/react-table"
import { Statement } from "../validations"
import { DataTableColumnHeader } from "@/components/ui/data-table/data-table-column-header"
import { Badge } from "@/components/ui/badge"

export const columns: ColumnDef<Statement>[] = [

    {
        accessorKey: "type_1",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Төрөл" />
        ),
        cell: ({ row }) => {
            const val = row.original.type_1

            if (val == 'Expense') {
                return <Badge variant="default" className="text-xs font-medium bg-red-400 hover:bg-red-500">Зарлага</Badge>
            }

            return <Badge variant="default" className="text-xs font-medium bg-green-400 hover:bg-green-500">Орлого</Badge>
        },
    },
    {
        accessorKey: "txn_amount",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Мөнгөн дүн" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_amount
            const formatted = new Intl.NumberFormat("en-US", {
                style: "currency",
                currency: "USD",
            }).format(val).replace(/\$/, "₮ ")

            return <div className="text-xs font-medium">{formatted}</div>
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
        accessorKey: "datetime_column",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Огноо" className=" w-56" />
        ),
        cell: ({ row }) => {
            const val = row.original.datetime_column

            return <div className="text-xs font-medium">{val}</div>
        },
    },

    {
        accessorKey: "description",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Гүйлгээний утга" />
        ),
        cell: ({ row }) => {
            const val = row.original.description

            return <div className="text-xs font-medium">{val}</div>
        },
    },

]
