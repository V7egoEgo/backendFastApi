import 'dotenv/config'
import express from 'express'
import cors from 'cors'
import helmet from 'helmet'
import morgan from 'morgan'
import { z } from 'zod'

const app = express()

const PORT = process.env.PORT || 4000
const CORS_ORIGIN = process.env.CORS_ORIGIN || 'http://localhost:3000'

app.use(helmet())
app.use(cors({
  origin: CORS_ORIGIN,
  methods: ['GET', 'POST', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization']
}))
app.use(express.json())
app.use(morgan('dev'))

// Health check
app.get('/healthz', (req, res) => res.json({ status: 'ok' }))

// Validation schema for contact form
const ContactSchema = z.object({
  name: z.string().min(1),
  phone: z.string().min(5),
  email: z.string().email().optional().or(z.literal('')).transform(v => v || undefined),
  category: z.string().min(1),
  message: z.string().min(1),
  agreement: z.boolean()
})

app.post('/api/forms/contact', async (req, res) => {
  const parseResult = ContactSchema.safeParse(req.body)
  if (!parseResult.success) {
    return res.status(400).json({ ok: false, error: 'ValidationError', details: parseResult.error.flatten() })
  }

  const data = parseResult.data

  // Here you can store data to DB or send email/Telegram
  // For now, just log and return success
  console.log('New contact form submission:', data)

  return res.json({ ok: true, message: 'Form received' })
})

// 404 handler
app.use((req, res) => {
  res.status(404).json({ ok: false, error: 'NotFound' })
})

// Error handler
app.use((err, req, res, next) => {
  console.error(err)
  res.status(500).json({ ok: false, error: 'ServerError' })
})

app.listen(PORT, () => {
  console.log(`API listening on http://localhost:${PORT}`)
  console.log(`CORS origin: ${CORS_ORIGIN}`)
})


