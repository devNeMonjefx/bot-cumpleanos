import os
import json
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
from datetime import datetime
from zoneinfo import ZoneInfo

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
CHANNEL_ID = int(os.getenv("CHANNEL_ID"))

ZONA_HORARIA = ZoneInfo("America/Santiago")
ARCHIVO_CUMPLES = "cumpleanos.json"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def cargar_cumpleanos():
    try:
        with open(ARCHIVO_CUMPLES, "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except FileNotFoundError:
        return []


def guardar_cumpleanos(cumpleanos):
    with open(ARCHIVO_CUMPLES, "w", encoding="utf-8") as archivo:
        json.dump(cumpleanos, archivo, indent=4, ensure_ascii=False)


@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")

    if not revisar_cumpleanos.is_running():
        revisar_cumpleanos.start()


@tasks.loop(hours=24)
async def revisar_cumpleanos():
    ahora = datetime.now(ZONA_HORARIA)
    dia_actual = ahora.day
    mes_actual = ahora.month

    canal = bot.get_channel(CHANNEL_ID)

    if canal is None:
        print("No encontré el canal. Revisa CHANNEL_ID.")
        return

    cumpleanos = cargar_cumpleanos()

    for persona in cumpleanos:
        if persona["dia"] == dia_actual and persona["mes"] == mes_actual:
            await canal.send(
                f"@everyone 🎉 Hoy está de cumpleaños <@{persona['discord_id']}> "
                f"({persona['nombre']}) 🎂\n"
                f"¡Feliz cumpleaños! 🥳"
            )


@revisar_cumpleanos.before_loop
async def antes_de_revisar():
    await bot.wait_until_ready()


@bot.group(name="cumple", invoke_without_command=True)
async def cumple(ctx):
    await ctx.send(
        "Usa:\n"
        "`!cumple añadir @usuario 25/12`\n"
        "`!cumple eliminar @usuario`\n"
        "`!cumples`"
    )


@cumple.command(name="añadir")
async def añadir_cumple(ctx, miembro: discord.Member, fecha: str):
    try:
        dia_texto, mes_texto = fecha.split("/")
        dia = int(dia_texto)
        mes = int(mes_texto)

        if dia < 1 or dia > 31 or mes < 1 or mes > 12:
            await ctx.send("❌ Fecha inválida. Usa el formato `25/12`.")
            return

    except ValueError:
        await ctx.send("❌ Formato incorrecto. Usa `!cumple añadir @usuario 25/12`.")
        return

    cumpleanos = cargar_cumpleanos()

    for persona in cumpleanos:
        if persona["discord_id"] == str(miembro.id):
            persona["nombre"] = miembro.display_name
            persona["dia"] = dia
            persona["mes"] = mes
            guardar_cumpleanos(cumpleanos)
            await ctx.send(f"✅ Cumpleaños actualizado para {miembro.mention}: `{dia}/{mes}`")
            return

    cumpleanos.append({
        "nombre": miembro.display_name,
        "discord_id": str(miembro.id),
        "dia": dia,
        "mes": mes
    })

    guardar_cumpleanos(cumpleanos)

    await ctx.send(f"✅ Cumpleaños añadido para {miembro.mention}: `{dia}/{mes}`")


@cumple.command(name="eliminar")
async def eliminar_cumple(ctx, miembro: discord.Member):
    cumpleanos = cargar_cumpleanos()

    nuevos_cumpleanos = [
        persona for persona in cumpleanos
        if persona["discord_id"] != str(miembro.id)
    ]

    if len(nuevos_cumpleanos) == len(cumpleanos):
        await ctx.send(f"❌ No encontré cumpleaños registrado para {miembro.mention}.")
        return

    guardar_cumpleanos(nuevos_cumpleanos)

    await ctx.send(f"🗑️ Cumpleaños eliminado para {miembro.mention}.")


@bot.command(name="cumples")
async def listar_cumples(ctx):
    cumpleanos = cargar_cumpleanos()

    if not cumpleanos:
        await ctx.send("No hay cumpleaños registrados todavía.")
        return

    cumpleanos_ordenados = sorted(cumpleanos, key=lambda p: (p["mes"], p["dia"]))

    mensaje = "🎂 **Cumpleaños registrados:**\n\n"

    for persona in cumpleanos_ordenados:
        mensaje += (
            f"• <@{persona['discord_id']}> - "
            f"`{persona['dia']:02d}/{persona['mes']:02d}`\n"
        )

    await ctx.send(mensaje)


bot.run(TOKEN)