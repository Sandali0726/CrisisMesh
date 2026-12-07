import {Portal} from '@/components/portal';import type {ReactNode} from 'react';export default function Layout({children}:{children:ReactNode}){return <Portal role="coordinator">{children}</Portal>}
