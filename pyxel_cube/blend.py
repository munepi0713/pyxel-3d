def blend(back, front, opacity):
    """
    2枚の画像（明るさの番号のバイト列）を、不透明度の割合で混ぜる

    結果 = front * opacity + back * (1 - opacity)

    1ピクセルずつ処理すると遅いので、掛け算は変換表（bytes.translate）で、
    足し算は画像全体を1つの大きな整数とみなして、まとめて行う。
    """
    # 2つの表の値の和は、同じ番号どうしなら元の番号に戻る。
    # どちらの表も番号とともに増えるので、違う番号どうしでも和は 255 を超えず、
    # 大きな整数として足しても隣のピクセルに繰り上がらない
    front_table = bytes(round(step * opacity) for step in range(256))
    back_table = bytes(step - front_table[step] for step in range(256))

    result = int.from_bytes(front.translate(front_table), "little")
    result += int.from_bytes(back.translate(back_table), "little")
    return result.to_bytes(len(front), "little")
