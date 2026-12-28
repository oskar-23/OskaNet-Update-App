import tkinter as tk
import random

# Ikkuna ja canvas
root = tk.Tk()
root.title("Vaave Hunt")
canvas = tk.Canvas(root, width=400, height=400, bg="white")
canvas.pack()

# Pistelaskuri
pisteet = 0
piste_teksti = canvas.create_text(10, 10, anchor="nw", text="Pisteet: 0", font=("Arial", 12, "bold"))

# Pelaaja (kolmio)
pelaaja_x = 200
player = canvas.create_polygon(pelaaja_x, 360, pelaaja_x - 10, 380, pelaaja_x + 10, 380, fill="black")

# Ammukset ja Vaavit
ammukset = []
vaavit = []

# Luo uusi Vaave
def luo_vaave():
    x = random.randint(20, 380)
    vaave = canvas.create_oval(x, 20, x + 20, 40, fill="lightblue")
    teksti = canvas.create_text(x + 10, 30, text="V", font=("Arial", 10, "bold"))
    vaavit.append((vaave, teksti))
    root.after(1500, luo_vaave)

# Ammu
def ammu(event=None):
    x = canvas.coords(player)[0]
    amm = canvas.create_rectangle(x - 2, 355, x + 2, 345, fill="red")
    ammukset.append(amm)

# Liiku vasemmalle
def liikuta_vasemmalle(event):
    global pelaaja_x
    if pelaaja_x > 10:
        pelaaja_x -= 10
        canvas.move(player, -10, 0)

# Liiku oikealle
def liikuta_oikealle(event):
    global pelaaja_x
    if pelaaja_x < 390:
        pelaaja_x += 10
        canvas.move(player, 10, 0)

# Kosketusnäyttö: liikuta pelaajaa sormen mukaan
def kosketus_liike(event):
    global pelaaja_x
    uusi_x = event.x
    siirto = uusi_x - pelaaja_x
    pelaaja_x = uusi_x
    canvas.move(player, siirto, 0)

# Kosketusnäyttö: ammu kun napautetaan yläosaa
def kosketus_ammu(event):
    if event.y < 200:
        ammu()

# Päivitä peli
def paivita():
    global pisteet

    # Ammusten liike
    for amm in list(ammukset):
        canvas.move(amm, 0, -5)
        if canvas.coords(amm)[1] < 0:
            canvas.delete(amm)
            ammukset.remove(amm)

    # Vaavien liike ja törmäykset
    for vaave, teksti in list(vaavit):
        canvas.move(vaave, 0, 1)
        canvas.move(teksti, 0, 1)

        for amm in list(ammukset):
            if canvas.bbox(amm) and canvas.bbox(vaave):
                if canvas.bbox(amm)[2] > canvas.bbox(vaave)[0] and canvas.bbox(amm)[0] < canvas.bbox(vaave)[2]:
                    if canvas.bbox(amm)[1] < canvas.bbox(vaave)[3] and canvas.bbox(amm)[3] > canvas.bbox(vaave)[1]:

                        # Poista osuneet
                        canvas.delete(vaave)
                        canvas.delete(teksti)
                        canvas.delete(amm)
                        vaavit.remove((vaave, teksti))
                        ammukset.remove(amm)

                        # Lisää piste
                        pisteet += 1
                        canvas.itemconfig(piste_teksti, text=f"Pisteet: {pisteet}")
                        break

    root.after(50, paivita)

# Näppäimet
canvas.bind_all("<space>", ammu)
canvas.bind_all("<Left>", liikuta_vasemmalle)
canvas.bind_all("<Right>", liikuta_oikealle)

# Kosketusnäyttö
canvas.bind("<Button-1>", kosketus_ammu)
canvas.bind("<B1-Motion>", kosketus_liike)

# Käynnistä peli
luo_vaave()
paivita()
root.mainloop()