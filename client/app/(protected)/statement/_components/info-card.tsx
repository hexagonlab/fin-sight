import {
    Card,
    CardContent,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { InfoCircledIcon } from "@radix-ui/react-icons"
import { BANKS, BankAccount, StatementFile, TxnDateRange } from "../validations"
import { format } from "date-fns"
import { Badge } from "@/components/ui/badge"
import { Logos } from "@/components/logos"
import { sortBy } from "lodash";

type InfoCardProps = {
    businessType: string,
    txnDateRange: TxnDateRange,
    bankAccounts: BankAccount[],
    files: StatementFile[]
}

export default function InfoCard({ businessType, txnDateRange, bankAccounts, files }: InfoCardProps) {

    const { min_txn_date: fromDate, max_txn_date: toDate } = txnDateRange
    const sortedFiles = sortBy(files, ['start_date'])
    return (
        <Card className="rounded-3xl">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-lg font-bold">
                    Дансны хуулгын мэдээлэл
                </CardTitle>
                <InfoCircledIcon className="w-4 h-4" />
            </CardHeader>
            <CardContent className="grid grid-cols-2 gap-8 text-sm">
                <div>
                    <h1 className=" font-semibold text-md mb-1">Хуулгын огноо</h1>
                    <div className="flex justify-between items-center">
                        <div className="font-light">Эхлэх огноо</div>
                        <div className="font-medium">{fromDate !== 'NA' ? format(new Date(fromDate), "yyyy-MM-dd") : fromDate} </div>
                    </div>
                    <div className="flex justify-between items-center">
                        <div className="font-light">Дуусах огноо</div>
                        <div className="font-medium">{toDate !== 'NA' ? format(new Date(toDate), "yyyy-MM-dd") : toDate}</div>
                    </div>
                    <Separator className="my-3" />
                    <div className="space-y-3">
                        <div className=" font-semibold text-md mb-1 flex justify-between">
                            <span>Файлууд</span>
                            <span>Хамрах хугацаа</span>
                        </div>
                        {sortedFiles.map(({ bank, start_date, end_date }, idx) => <div key={`f-${idx}`} className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <Badge variant="outline" className="font-medium text-muted-foreground">{Logos[bank as keyof typeof Logos]}</Badge>
                                <div>{BANKS[bank as keyof typeof BANKS]}</div>
                            </div>
                            <div className="text-xs">{start_date} ~ {end_date}</div>
                        </div>)}
                    </div>
                    <Separator className="my-3" />
                    <h1 className=" font-semibold text-md mb-1">Бизнесийн төрөл</h1>
                    <div className="flex justify-between items-center">
                        <Badge variant={'outline'}>{businessType}</Badge>
                    </div>
                </div>
                <div className="space-y-3">
                    <h1 className=" font-semibold text-md mb-1">Дансны мэдээлэл</h1>

                    {bankAccounts.map(({ bank, user_account_no, last_name, first_name }, idx) => (
                        <div key={`ba-${idx}`} className="p-2 rounded-md border flex gap-2 items-center">
                            <Badge variant="outline" className="font-medium text-muted-foreground">{Logos[bank as keyof typeof Logos]}</Badge>
                            <div>
                                <div className="font-light capitalize">{bank}</div>
                                <div className="font-medium">{user_account_no}</div>

                            </div>
                            <div className="grow text-right">
                                <div className="font-light uppercase text-xs">{last_name}</div>
                                <div className="font-medium uppercase text-md">{first_name}</div>
                            </div>

                        </div>

                    ))}



                </div>
            </CardContent>
        </Card>
    )
}
