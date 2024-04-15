'use client'

import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

type YearSelectorProps = {
    value: string
    onChange: (value: string) => void,
    years: string[]
}

export default function YearSelector({ value, onChange, years }: YearSelectorProps) {

    return (
        <Select onValueChange={onChange} defaultValue={value}>
            <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Select a fruit" />
            </SelectTrigger>
            <SelectContent>
                {years.map((year) => (
                    <SelectItem key={year} value={year}>
                        {year}
                    </SelectItem>
                ))}
            </SelectContent>
        </Select>
    )
}
