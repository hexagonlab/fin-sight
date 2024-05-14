import { createClient } from "@/utils/supabase/server";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "./ui/card";
import { Button } from "./ui/button";
import { LogOut } from 'lucide-react';

export default async function AuthButton() {
  const supabase = createClient();

  const {
    data: { user },
  } = await supabase.auth.getUser();

  const signOut = async () => {
    "use server";

    const supabase = createClient();
    await supabase.auth.signOut();
    return redirect("/login");
  };

  return user ? (
    <Card className="rounded-3xl">
      <CardHeader>
        <CardTitle className="flex items-start gap-8">
          <div className="flex flex-col gap-2">
            <h1 className="text-2xl">Сайн уу</h1>
            <p className="text-sm font-light">{user.email}</p>
          </div>
        
          <form action={signOut}>
            <Button type="submit" variant={'outline'} size={'icon'} className="bg-foreground rounded-full border border-foreground group cursor-pointer">
              <LogOut className="h-4 w-4 text-background group-hover:text-foreground" />
            </Button>
          </form>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div className="h-12"></div>
      </CardContent>
      <CardFooter>
        <p className=" text-[10px]">
            Powered by © {" "}
            <a
                href="https://gopay.mn/"
                target="_blank"
                className="font-bold hover:underline"
                rel="noreferrer"
            >
                 Sainscore 
            </a>
            {" "}2024
        </p>
      </CardFooter>
      
    </Card>
  ) : (
    <Link
      href="/login"
      className="py-2 px-3 flex rounded-md no-underline"
    >
      Нэвтрэх
    </Link>
  );
}
