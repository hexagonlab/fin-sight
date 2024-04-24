'use client'

import { useEffect, useState } from "react"
import ReportForm from "./report-form"
import StatementForm from "./statement-form"
import { FType } from "@/lib/types"

export default function FormWrapper() {
    const [files, setFiles] = useState<FType[]>([])

    useEffect(() => {
      console.log('Files changed', files)
    
    }, [files])
    

    return (
        <div className="grid grid-cols-2 gap-6">
            <StatementForm  files={files} setFiles={setFiles}/>
            <ReportForm files={files} setFiles={setFiles}/>
            </div>
    )
}
