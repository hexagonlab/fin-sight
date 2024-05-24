import { Icons } from "@/components/icons";

export default function Loading() {
    
    return (
        <div className="flex flex-col gap-6 items-center max-w-4xl mt-9">
            <Icons.spinner className={"mr-2 h-16 w-16 animate-spin"} />
            <h1 className="text-2xl">Ачааллаж байна...</h1>
        </div>
    )
  }