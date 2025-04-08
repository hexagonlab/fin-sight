"use client"

import { ColumnDef } from "@tanstack/react-table"
import { Transaction } from "../../validations"
import { DataTableColumnHeader } from "@/components/ui/data-table/data-table-column-header"
import { Badge } from "@/components/ui/badge"
import { format } from "date-fns"
import { tugrikFormatter } from "@/lib/utils"

export const txnsColumns: ColumnDef<Transaction>[] = [

    {
        accessorKey: "txn_type",
        filterFn: (row, id, value) => {
            return value.includes(row.getValue(id))
        },
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Төрөл" className="p-2" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_type

            if (val == 'Expense') {
                return <Badge variant="default" className="text-xs font-medium bg-orange-400 hover:bg-orange-500">{val}</Badge>
            }
            if (val == 'Error') {
                return <Badge variant="default" className="text-xs font-medium bg-red-400 hover:bg-red-500">{val}</Badge>
            }

            return <Badge variant="default" className="text-xs font-medium bg-green-400 hover:bg-green-500">{val}</Badge>
        },
    },
    {
        id: 'txn_label',
        accessorKey: "txn_label",
        filterFn: (row, id, value) => {
            return value.includes(row.getValue(id))
        },
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Ангилал" className="p-2 w-32" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_label

            return <Badge variant={'outline'} >{val}</Badge>
        },
    },
    {
        id: "txn_date",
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
        id: "txn_amount",
        accessorKey: "txn_amount",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Мөнгөн дүн" className="p-2" />
        ),
        cell: ({ row }) => {
            const val = row.original.txn_amount

            if (!val) {
                return <div className="text-xs font-medium text-right">0 ₮</div>
            }

            return <div className="text-xs font-medium text-right">{tugrikFormatter(val)}</div>
        },
    },
    {
        accessorKey: "transfer_acc_no",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Харьцсан дансны дугаар" />
        ),
        cell: ({ row }) => {
            const val = row.original.transfer_acc_no

            return <div className="text-xs font-medium">{val == '0' ? 'N/A' : val}</div>
        },
    },
    {
        accessorKey: "transfer_acc_name",
        header: ({ column }) => (
            <DataTableColumnHeader column={column} title="Харьцсан дансны нэр" />
        ),
        cell: ({ row }) => {
            const val = row.original.transfer_acc_name

            return <div className="text-xs font-medium">{String(val).toUpperCase() == 'NAN' ? 'N/A' : val}</div>
        },
    },
    {
        id: "txn_description",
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