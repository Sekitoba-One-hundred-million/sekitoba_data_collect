import json
import time
import datetime
from bs4 import BeautifulSoup

import SekitobaLibrary as lib
import SekitobaDataManage as dm
import SekitobaPsql as ps

LOG_DIR = "/Volumes/Gilgamesh/sekitoba-log/"
HORCE_ID = "horce_id"


def num_check(num):
    if len(num) == 1:
        return "0" + num
    else:
        return num


def horce_data_collect(soup):
    horce_data_list = []
    index_key_data = {}
    table_tag = soup.findAll("table")

    for table in table_tag:
        class_name = table.get("class")

        if (
            not class_name == None
            and len(class_name) == 2
            and class_name[0] == "db_h_race_results"
            and class_name[1] == "nk_tb_common"
        ):
            th_tag = table.find("thead").findAll("th")
            for i in range(0, len(th_tag)):
                data_key = lib.text_replace(th_tag[i].text)

                if data_key in lib.CHANGE_CURRENT_KEY_DATA:
                    index_key_data[i] = lib.CHANGE_CURRENT_KEY_DATA[data_key]

    tr_tag = soup.findAll("tr")

    for i in range(0, len(tr_tag)):
        td_tag = tr_tag[i].findAll("td")
        if 2 < len(td_tag) and td_tag[3].get("class") != None and td_tag[3].get("class")[0] == "txt_right":
            horce_data = {}
            for r in range(0, len(td_tag)):
                if r in index_key_data:
                    text_data = lib.text_replace(td_tag[r].text)

                    try:
                        horce_data[index_key_data[r]] = float(text_data)
                    except:
                        horce_data[index_key_data[r]] = text_data

            if not len(horce_data) == 0:
                horce_data_list.append(horce_data)

    return horce_data_list


def time_index_collect(soup):
    result = {}
    tr_tag = soup.findAll("tr")

    for i in range(0, len(tr_tag)):
        td_tag = tr_tag[i].findAll("td")

        if 2 < len(td_tag) and td_tag[3].get("class") != None and td_tag[3].get("class")[0] == "txt_right":
            time_index = td_tag[20].text.replace("\n", "").replace(" ", "")
            day_key = td_tag[0].text.replace("\n", "").replace(" ", "")

            try:
                result[day_key] = float(time_index)
            except:
                result[day_key] = 0

    return result


def baba_index_collect(soup):
    result = {}
    tr_tag = soup.findAll("tr")

    for i in range(0, len(tr_tag)):
        td_tag = tr_tag[i].findAll("td")

        if 2 < len(td_tag) and td_tag[3].get("class") != None and td_tag[3].get("class")[0] == "txt_right":
            baba_index = td_tag[17].text.replace("\n", "").replace(" ", "")
            day_key = td_tag[0].text.replace("\n", "").replace(" ", "")

            try:
                result[day_key] = float(baba_index)
            except:
                result[day_key] = 0

    return result


def race_data_search(url):
    current_race_data = {}
    r, requestSucess = lib.request(url)

    if not requestSucess:
        print("Error: {}".format(url))
        return current_race_data

    soup = BeautifulSoup(r.content, "html.parser")
    span_tag = soup.findAll("span")

    for span in span_tag:
        class_name = span.get("class")

        if class_name != None and class_name[0] == "HorseName":
            a_tag = span.find("a")

            if not a_tag == None:
                horce_name = a_tag.get("title")
                h_url = a_tag.get("href")
                horce_id = h_url.split("/")[-1]
                current_race_data[horce_id] = None

    return current_race_data


def main():
    horce_data = dm.pickle_load("horce_data_storage.pickle")
    psql_horce_data = ps.HorceData()
    horce_id_list = psql_horce_data.get_all_horce_id()
    driver = lib.driver_start()
    driver = lib.login(driver)
    aa = len(horce_id_list)

    for horce_id in horce_id_list:
        print(aa)
        aa -= 1

        try:
            int(horce_id)
        except:
            continue

        if horce_id in horce_data:
            continue

        lib.dic_append(horce_data, horce_id, {})

        url = "https://db.netkeiba.com/horse/{}".format(horce_id)
        current_horce_data = {}

        for i in range(0, 2):
            soup, driver = lib.get_driver_soup(driver, url, netkeiba_login=True)
            current_horce_data = horce_data_collect(soup)

            if len(current_horce_data) == 0:
                print("restart horce_id:{}".format(horce_id))
                lib.wait_proxy(remove=True)
                driver = lib.driver_restart(driver)
                driver = lib.login(driver)
            else:
                break

        horce_data[horce_id] = current_horce_data

        if aa % 200 == 0:
            dm.pickle_upload("horce_data_storage.pickle", horce_data)

    for horce_id in horce_id_list:
        psql_horce_data.update_data("past_data", json.dumps(horce_data[horce_id], ensure_ascii=False), horce_id)


if __name__ == "__main__":
    main()
