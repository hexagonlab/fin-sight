"use client"

import { Cross2Icon } from "@radix-ui/react-icons"
import { Row, Table } from "@tanstack/react-table"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { mkConfig, generateCsv, download } from 'export-to-csv'

import { DataTableFacetedFilter } from "./data-table-faceted-filter"
import { Transaction } from "../../validations"

const csvConfig = mkConfig({
  fieldSeparator: ',',
  filename: 'sample', // export file name (without .csv)
  decimalSeparator: '.',
  useKeysAsHeaders: true,
})


interface DataTableToolbarProps<TData> {
  table: Table<TData>
  labels: {
    label: string
    value: string
    icon?: React.ComponentType<{ className?: string }>
  }[]
  types: {
    label: string
    value: string
    icon?: React.ComponentType<{ className?: string }>
  }[]
}



export function DataTableToolbar<TData>({
  table,
  labels,
  types
}: DataTableToolbarProps<TData>) {
  // export function
  // Note: change _ in Row<_>[] with your Typescript type.
  const exportExcel = (rows: Row<any>[]) => {
    const rowData = rows.map((row) => {
      return {
        date: row.original.txn_date,
        label: row.original.txn_label,
        balance: row.original.txn_amount,
        description: row.original.txn_description,
      }
    })
    const csv = generateCsv(csvConfig)(rowData)
    download(csvConfig)(csv)
  }


  const isFiltered = table.getState().columnFilters.length > 0

  return (
    <div className="flex items-center justify-between border border-gray-500 rounded-md p-4">
      <div className="flex flex-1 items-center space-x-2">
        {/* <Input
          placeholder="Filter tasks..."
          value={(table.getColumn("title")?.getFilterValue() as string) ?? ""}
          onChange={(event) =>
            table.getColumn("title")?.setFilterValue(event.target.value)
          }
          className="h-8 w-[150px] lg:w-[250px]"
        /> */}
        {table.getColumn("txn_label") && (
          <div className="flex gap-4">
          <DataTableFacetedFilter
            column={table.getColumn("txn_label")}
            title="Ангилал"
            options={labels}
          />
          <DataTableFacetedFilter
            column={table.getColumn("txn_type")}
            title="Төрөл"
            options={types}
          />
          </div>
        )}
        {isFiltered && (
          <Button
            variant="ghost"
            onClick={() => table.resetColumnFilters()}
            className="h-8 px-2 lg:px-3"
          >
            Цэвэрлэх
            <Cross2Icon className="ml-2 h-4 w-4" />
          </Button>
        )}
      </div>
      <Button onClick={() => exportExcel(table.getFilteredRowModel().rows)}>CSV татах</Button>
    </div>
  )
}