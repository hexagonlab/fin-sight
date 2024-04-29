'use client'

import { useState } from "react"
import ReportForm from "./report-form"
import StatementForm from "./statement-form"
import { FType } from "@/lib/types"

export default function FormWrapper() {
    const [files, setFiles] = useState<FType[]>([])
    
    return (
        <div className="flex flex-col gap-6">
            <StatementForm  files={files} setFiles={setFiles}/>
            <ReportForm files={files} setFiles={setFiles}/>
        </div>
    )
}
