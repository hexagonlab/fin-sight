import { Icons } from "@/components/icons"
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card"
import { LayersIcon } from "@radix-ui/react-icons"

type BusinessCardProps = {
    businessType: string
}

export default function BusinessCard({ businessType }: BusinessCardProps) {

    return (
        <Card >
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium ">
                    Бизнессийн төрөл
                </CardTitle>
                <LayersIcon />
            </CardHeader>
            <CardContent >
                <div className="text-2xl font-bold">{businessType}</div>
            </CardContent>
        </Card>
    )
}
