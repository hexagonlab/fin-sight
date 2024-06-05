import * as React from "react"

import { ScrollArea } from "@/components/ui/scroll-area"
import { Separator } from "@/components/ui/separator"
import { Frequency } from "../validations"
import { tugrikFormatter } from "@/lib/utils"

type FrequencyCardProps = {
    title: string
    data: Frequency[]
}

export function FrequencyCard({ title, data }: FrequencyCardProps) {
    return (
        <ScrollArea className="h-72 w-full rounded-md border">
            <div className="p-4">
                <h3 className="mb-4 text-sm font-bold leading-none">{title}</h3>
                {data.map(({ transaction_frequency, transfer_acc_no, transfer_acc_name, total_amount }, idx) => (
                    <div key={`${title}-${idx}`}>
                        <div className="grid grid-cols-8 items-center text-xs">
                            <div className="flex flex-col items-start leading-none col-span-3">
                                <div className="font-medium">{transfer_acc_no}</div>
                                <div className="">{transfer_acc_name}</div>
                            </div>
                            <div className=" col-span-3 flex justify-end">{tugrikFormatter(total_amount)}</div>
                            <div className=" col-span-2 flex justify-end">{transaction_frequency} удаа</div>
                        </div>
                        <Separator className="my-2" />
                    </div>
                ))}
            </div>
        </ScrollArea>
    )
}