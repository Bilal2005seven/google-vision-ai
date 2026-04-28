import { useMemo, useState } from 'react'
import Card from './Card'

export default function FileUploadCard({
  title,
  onFileSelected,
}: {
  title: string
  onFileSelected: (file: File) => void
}) {
  const [file, setFile] = useState<File | null>(null)

  const fileName = useMemo(() => file?.name ?? 'No file selected', [file])

  return (
    <Card title={title}>
      <div className="space-y-3">
        <input
          className="block w-full text-sm"
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => {
            const f = e.target.files?.[0]
            if (!f) return
            setFile(f)
            onFileSelected(f)
          }}
        />
        <div className="text-sm text-gray-600">{fileName}</div>
      </div>
    </Card>
  )
}

