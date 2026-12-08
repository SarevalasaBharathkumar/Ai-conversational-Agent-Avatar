'use client';

import * as React from 'react';
import { ThemeProvider as NextThemesProvider } from 'next-themes';

export function ThemeProvider({
  children,
  ...props
}: React.ComponentProps<typeof NextThemesProvider>) {
  return (
    <NextThemesProvider
      attribute="class"
      defaultTheme="light"        // force light mode
      enableSystem={false}       // disable system theme detection
      disableTransitionOnChange
      {...props}
    >
      {children}
      {/* ThemeToggle removed as requested */}
    </NextThemesProvider>
  );
}
