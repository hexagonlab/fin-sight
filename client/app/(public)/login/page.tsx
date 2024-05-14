import { headers } from "next/headers";
import { createClient } from "@/utils/supabase/server";
import { redirect } from "next/navigation";
import { SubmitButton } from "./submit-button";
import { Card } from "@/components/ui/card";
import { Icons } from "@/components/icons";

export default function Login({
  searchParams,
}: {
  searchParams: { message: string };
}) {
  const signIn = async (formData: FormData) => {
    "use server";

    const email = formData.get("email") as string;
    const password = formData.get("password") as string;
    const supabase = createClient();

    const { error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    if (error) {
      return redirect("/login?message=Could not authenticate user");
    }

    return redirect("/");
  };

  const signUp = async (formData: FormData) => {
    "use server";

    const origin = headers().get("origin");
    const email = formData.get("email") as string;
    const password = formData.get("password") as string;
    const supabase = createClient();

    const { error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        emailRedirectTo: `${origin}/auth/callback`,
      },
    });

    console.log({ error })

    if (error) {
      return redirect("/login?message=Could not authenticate user");
    }

    return redirect("/login?message=Check email to continue sign in process");
  };

  return (
    <div className="flex-1 flex flex-col w-full px-8 sm:max-w-3xl justify-center gap-2">
      <Card className="grid grid-cols-2 gap-4 p-8">
          <div className="flex flex-col">
            {<Icons.logo className=" -mx-6 h-12"/>}
            <div className="flex-1"></div>
            <div className="text-sm font-medium">TITAN CRA CIB LLC</div>
          </div>
          <form className="animate-in flex-1 flex flex-col w-full justify-center gap-2 text-foreground">
            <h1 className="text-3xl font-bold mb-4">Нэвтрэх</h1>
            {/* <label className="text-md" htmlFor="email">
              Цахим шуудан
            </label> */}
            <input
              className="rounded-lg px-6 py-4 bg-gray-200 placeholder:font-medium border mb-6 focus:bg-inherit"
              name="email"
              placeholder="Цахим шуудан"
              required
              autoComplete={'off'}
            />
            {/* <label className="text-md" htmlFor="password">
              Нууц үг
            </label> */}
            <input
              className="rounded-lg px-6 py-4 bg-gray-200 placeholder:font-medium border mb-6 focus:bg-inherit"
              type="password"
              name="password"
              placeholder="Нууц үг"
              required
              autoComplete={'off'}
            />
            <SubmitButton
              formAction={signIn}
              className="bg-foreground rounded-lg px-6 py-3 text-background mb-2 hover:bg-slate-700"
              pendingText="Нэвтэрч байна..."
            >
              Нэвтрэх
            </SubmitButton>
            <SubmitButton
              formAction={signUp}
              className="bg-background rounded-lg px-6 py-3 text-foreground mb-2 border hover:bg-green-700 hover:text-background"
              pendingText="Бүртгэж байна..."
            >
              Бүртгүүлэх
            </SubmitButton>
            {searchParams?.message && (
              <p className="mt-4 p-4 bg-foreground/10 text-foreground text-center">
                {searchParams.message}
              </p>
            )}
          </form>
      </Card>
    </div>
  );
}
