import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { getStatements } from "./actions/statement";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Statement } from "./validations";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ChevronRightIcon } from "@radix-ui/react-icons";

export default async function ProtectedPage() {
  const supabase = createClient();

  const { data: { user } } = await supabase.auth.getUser();

  if (!user) {
    return redirect("/login");
  }

  const { data: statements, error } = await getStatements();

  console.log({ statements })

  return (
    <div className="animate-in flex-1 flex flex-col gap-8 w-full px-4">
      <h2 className="font-bold text-4xl mb-4 text-center">Дансны хуулгууд</h2>
      <div className="flex gap-6 items-start flex-1 justify-center">
        {statements && statements.length > 0 && <Card>
          <CardHeader>
            <CardTitle className="text-center">
              <Button asChild >
                <Link href="/statement/create">Шинэ хуулга оруулах</Link>
              </Button>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-8 border-t p-4 max-h-96 overflow-y-auto">
            {statements?.map(({ file_name, id, created_at }: Statement) => (

              <div key={id} className="group flex items-center gap-4 p-2 rounded-md border-none cursor-pointer hover:border hover:bg-foreground hover:text-background">
                <div className="space-y-1 block">
                  <p className="text-sm font-medium leading-none ">{file_name}</p>
                  <p className="text-sm text-muted-foreground group-hover:text-background">
                    Үүсгэсэн: {new Date(created_at).toLocaleDateString()}
                  </p>
                </div>
                <Button asChild variant="outline" size="icon">
                  <Link href={`/statement/${id}`}>
                    <ChevronRightIcon className="h-4 w-4 group-hover:text-black" />
                  </Link>
                </Button>
              </div>

            ))}
          </CardContent>
        </Card>}

      </div>
    </div>
  );
}
