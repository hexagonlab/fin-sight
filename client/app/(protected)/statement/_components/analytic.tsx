'use client'

import { DataTable } from '@/components/ui/data-table/data-table'
import React from 'react'
import { columns } from './columns'
import { Statement } from '../validations'

type TProps = {
    data: Statement[]
    loading: boolean
}

function Loading() {
    return (
        <div className="flex-1 flex items-center justify-center">
            <div className="animate-spin rounded-full h-32 w-32 border-t-2 border-b-2 border-gray-900"></div>
        </div>
    )
}

export default function Analytic({ data, loading }: TProps) {

    console.log(`data changed`, data)
    return (
        <div className="px-6 flex-1 flex flex-col border-l">
            {loading ? <Loading /> : data.length > 0 ? <DataTable columns={columns} data={data} /> : null}

        </div>
    )
}
