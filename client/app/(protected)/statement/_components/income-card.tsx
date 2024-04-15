import { Icons } from "@/components/icons"
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { Income } from "../validations"

type IncomeCardProps = {
    data: Income[]
}

const calculate = (incomes: Income[]): {
    last: number,
    previous: number,
} => {
    let last = 0;
    let previous = 0;

    if (incomes.length >= 2) {
        last = incomes[incomes.length - 1].txn_amount;
        previous = incomes[incomes.length - 2].txn_amount;
    } else if (incomes.length === 1) {
        last = incomes[0].txn_amount;
        previous = 0;
    } else {
        last = 0;
        previous = 0;
    }
    return {
        last,
        previous,
    }
}

export default function IncomeCard({ data }: IncomeCardProps) {
    const { last } = calculate(data);

    return (
        <Card >
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Орлого
                </CardTitle>
                <Icons.tugrik />
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{last.toLocaleString()} ₮</div>
            </CardContent>
        </Card>
    )
}
